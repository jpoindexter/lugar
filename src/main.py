"""
FastAPI application entry point for Lugar.

This module provides the REST API for:
- Querying listings
- Managing preferences
- Health checks
- Metrics endpoint (Prometheus)
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from src.config import get_config_summary, settings
from src.database import Listing, get_db_session, health_check
from src.logging_config import get_logger
from src.sentry_config import init_sentry


logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup/shutdown events.

    Args:
        app: FastAPI application instance
    """
    # Startup
    logger.info("api_starting", environment=settings.ENVIRONMENT)

    # Initialize Sentry
    init_sentry()

    # Check database connection
    if not health_check():
        logger.error("database_connection_failed")
        raise RuntimeError("Database connection failed")

    logger.info("api_started")

    yield

    # Shutdown
    logger.info("api_stopping")


# Create FastAPI app
app = FastAPI(
    title="Lugar API",
    description="AI-powered apartment finder for Barcelona",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "name": "Lugar API",
        "version": "0.1.0",
        "description": "AI-powered apartment finder",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health():
    """
    Health check endpoint.

    Returns:
        Health status of all services (503 if unhealthy)
    """
    db_healthy = health_check()

    status_code = 200 if db_healthy else 503
    response_data = {
        "status": "healthy" if db_healthy else "unhealthy",
        "database": "connected" if db_healthy else "disconnected",
        "environment": settings.ENVIRONMENT,
    }

    if not db_healthy:
        raise HTTPException(status_code=503, detail=response_data)

    return response_data


@app.get("/config")
async def config():
    """
    Get current configuration summary (sanitized).

    Returns:
        Configuration summary with redacted secrets
    """
    return get_config_summary()


@app.get("/listings")
async def list_listings(
    limit: int = Query(default=50, ge=1, le=100, description="Maximum number of listings"),
    offset: int = Query(default=0, ge=0, description="Pagination offset"),
    min_score: int | None = Query(default=None, ge=0, le=100, description="Minimum AI score"),
    is_active: bool = Query(default=True, description="Filter by active status"),
):
    """
    Get listings with pagination and filtering.

    Args:
        limit: Maximum number of listings to return
        offset: Pagination offset
        min_score: Minimum AI score filter
        is_active: Filter by active status

    Returns:
        List of listings
    """
    try:
        with get_db_session() as session:
            query = session.query(Listing)

            # Apply filters
            if is_active is not None:
                query = query.filter(Listing.is_active == is_active)

            if min_score is not None:
                query = query.filter(Listing.ai_score >= min_score)

            # Order by score (highest first) and date (newest first)
            query = query.order_by(
                Listing.ai_score.desc().nullslast(),
                Listing.first_seen_at.desc(),
            )

            # Get total count before pagination
            total_query = session.query(Listing)
            if is_active is not None:
                total_query = total_query.filter(Listing.is_active == is_active)
            if min_score is not None:
                total_query = total_query.filter(Listing.ai_score >= min_score)
            total = total_query.count()

            # Pagination
            query = query.limit(limit).offset(offset)

            listings = query.all()

            return {
                "total": total,
                "count": len(listings),
                "limit": limit,
                "offset": offset,
                "listings": [listing.to_dict() for listing in listings],
            }

    except Exception as e:
        logger.error("list_listings_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to fetch listings") from e


@app.get("/listings/{listing_id}")
async def get_listing(listing_id: int):
    """
    Get a single listing by ID.

    Args:
        listing_id: Listing ID

    Returns:
        Listing details
    """
    try:
        with get_db_session() as session:
            listing = session.query(Listing).filter(Listing.id == listing_id).first()

            if not listing:
                raise HTTPException(status_code=404, detail="Listing not found")

            return listing.to_dict()

    except HTTPException:
        raise
    except Exception as e:
        logger.error("get_listing_failed", listing_id=listing_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to fetch listing") from e


@app.get("/stats")
async def stats():
    """
    Get statistics about listings.

    Returns:
        Statistics summary
    """
    try:
        with get_db_session() as session:
            total = session.query(Listing).count()
            active = session.query(Listing).filter(Listing.is_active == True).count()
            favorited = session.query(Listing).filter(Listing.is_favorited == True).count()

            # Score distribution
            high_score = (
                session.query(Listing)
                .filter(Listing.ai_score >= 80)
                .filter(Listing.is_active == True)
                .count()
            )
            medium_score = (
                session.query(Listing)
                .filter(Listing.ai_score >= 60, Listing.ai_score < 80)
                .filter(Listing.is_active == True)
                .count()
            )
            low_score = (
                session.query(Listing)
                .filter(Listing.ai_score < 60)
                .filter(Listing.is_active == True)
                .count()
            )

            return {
                "total_listings": total,
                "active_listings": active,
                "favorited_listings": favorited,
                "score_distribution": {
                    "high_80_100": high_score,
                    "medium_60_79": medium_score,
                    "low_0_59": low_score,
                },
            }

    except Exception as e:
        logger.error("stats_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to fetch stats") from e


@app.get("/metrics")
async def metrics():
    """
    Prometheus metrics endpoint.

    Returns:
        Prometheus-formatted metrics
    """
    try:
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST,
        )
    except Exception as e:
        logger.error("metrics_failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate metrics") from e


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
