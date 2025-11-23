"""
Database models and session management for Lugar.

This module defines all SQLAlchemy models and provides database connectivity
with connection pooling, health checks, and retry logic.

Models:
    - Listing: Apartment listing data
    - ScrapingRun: Job execution history
    - Notification: Telegram notification tracking
"""

import contextlib
from collections.abc import Generator
from datetime import datetime

from src.logging_config import get_logger
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Engine,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, relationship, sessionmaker
from sqlalchemy.pool import NullPool, QueuePool

from src.config import settings


logger = get_logger(__name__)

# Base class for all models
Base = declarative_base()


class Listing(Base):
    """
    Apartment listing model.

    Stores all data about an apartment listing including location, pricing,
    features, and AI analysis results.
    """

    __tablename__ = "listings"

    # Primary key
    id = Column(Integer, primary_key=True, autoincrement=True)

    # External IDs (for deduplication across sources)
    external_id = Column(String(255), unique=True, nullable=False, index=True)
    source = Column(String(50), nullable=False, index=True)  # 'idealista', 'fotocasa', etc.

    # Basic info
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    url = Column(Text, nullable=False)

    # Location
    address = Column(String(500), nullable=True)
    neighborhood = Column(String(200), nullable=True, index=True)
    district = Column(String(200), nullable=True)
    city = Column(String(100), nullable=False, default="Barcelona")
    postal_code = Column(String(20), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    geo_provider = Column(String(20), nullable=True, index=True)  # 'radar' or 'osm'

    # Pricing
    price = Column(Integer, nullable=False, index=True)  # Monthly rent in EUR
    deposit = Column(Integer, nullable=True)  # Security deposit in EUR
    agency_fee = Column(Integer, nullable=True)  # Agency fee in EUR

    # Property details
    size = Column(Integer, nullable=True, index=True)  # Square meters
    bedrooms = Column(Integer, nullable=True, index=True)
    bathrooms = Column(Float, nullable=True)  # Can be 1.5, 2.5, etc.
    floor = Column(String(20), nullable=True)  # 'ground', '1', '2', 'penthouse', etc.

    # Features (stored as JSON)
    features = Column(JSONB, nullable=True, default=dict)
    # Example: {
    #   "elevator": true,
    #   "balcony": true,
    #   "air_conditioning": true,
    #   "furnished": "partial",
    #   "pets_allowed": false,
    #   "parking": "included"
    # }

    # Media
    photos = Column(JSON, nullable=True, default=list)  # List of photo URLs
    photo_count = Column(Integer, nullable=True)
    has_video = Column(Boolean, nullable=True, default=False)
    has_virtual_tour = Column(Boolean, nullable=True, default=False)

    # AI Analysis
    ai_score = Column(Integer, nullable=True, index=True)  # 0-100 match score
    ai_reasoning = Column(Text, nullable=True)  # Why it got this score
    ai_pros = Column(JSON, nullable=True, default=list)  # List of pros
    ai_cons = Column(JSON, nullable=True, default=list)  # List of cons
    ai_red_flags = Column(JSON, nullable=True, default=list)  # Potential issues
    ai_analyzed_at = Column(DateTime, nullable=True)

    # Status tracking
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    is_favorited = Column(Boolean, nullable=False, default=False, index=True)
    viewed_at = Column(DateTime, nullable=True)  # When user viewed it
    contacted_at = Column(DateTime, nullable=True)  # When user contacted landlord

    # Timestamps
    first_seen_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    last_seen_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    notifications = relationship("Notification", back_populates="listing")
    scraping_run = relationship("ScrapingRun", back_populates="listings")
    scraping_run_id = Column(Integer, ForeignKey("scraping_runs.id"), nullable=True)

    def __repr__(self) -> str:
        return (
            f"<Listing(id={self.id}, external_id='{self.external_id}', "
            f"source='{self.source}', price={self.price}, score={self.ai_score})>"
        )

    def to_dict(self) -> dict:
        """Convert listing to dictionary for API responses."""
        return {
            "id": self.id,
            "external_id": self.external_id,
            "source": self.source,
            "title": self.title,
            "description": self.description,
            "url": self.url,
            "address": self.address,
            "neighborhood": self.neighborhood,
            "district": self.district,
            "city": self.city,
            "postal_code": self.postal_code,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "geo_provider": self.geo_provider,
            "price": self.price,
            "deposit": self.deposit,
            "agency_fee": self.agency_fee,
            "size": self.size,
            "bedrooms": self.bedrooms,
            "bathrooms": self.bathrooms,
            "floor": self.floor,
            "features": self.features,
            "photos": self.photos,
            "photo_count": self.photo_count,
            "has_video": self.has_video,
            "has_virtual_tour": self.has_virtual_tour,
            "ai_score": self.ai_score,
            "ai_reasoning": self.ai_reasoning,
            "ai_pros": self.ai_pros,
            "ai_cons": self.ai_cons,
            "ai_red_flags": self.ai_red_flags,
            "ai_analyzed_at": self.ai_analyzed_at.isoformat() if self.ai_analyzed_at else None,
            "is_active": self.is_active,
            "is_favorited": self.is_favorited,
            "viewed_at": self.viewed_at.isoformat() if self.viewed_at else None,
            "contacted_at": self.contacted_at.isoformat() if self.contacted_at else None,
            "first_seen_at": self.first_seen_at.isoformat() if self.first_seen_at else None,
            "last_seen_at": self.last_seen_at.isoformat() if self.last_seen_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class ScrapingRun(Base):
    """
    Scraping job execution history.

    Tracks each scraping job's metadata, success/failure, and performance metrics.
    """

    __tablename__ = "scraping_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Job metadata
    source = Column(String(50), nullable=False, index=True)  # 'idealista', 'fotocasa', etc.
    status = Column(String(20), nullable=False, index=True)  # 'running', 'success', 'failed'

    # Execution times
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, nullable=True)  # Calculated on completion

    # Results
    listings_found = Column(Integer, nullable=True, default=0)
    new_listings = Column(Integer, nullable=True, default=0)
    updated_listings = Column(Integer, nullable=True, default=0)
    pages_scraped = Column(Integer, nullable=True, default=0)

    # Error tracking
    error_message = Column(Text, nullable=True)
    error_type = Column(String(100), nullable=True)
    traceback = Column(Text, nullable=True)

    # Configuration snapshot
    config = Column(JSONB, nullable=True)  # Search criteria used for this run

    # Relationships
    listings = relationship("Listing", back_populates="scraping_run")

    def __repr__(self) -> str:
        return (
            f"<ScrapingRun(id={self.id}, source='{self.source}', "
            f"status='{self.status}', new_listings={self.new_listings})>"
        )


class Notification(Base):
    """
    Telegram notification tracking.

    Records every notification sent to avoid duplicate alerts and track user engagement.
    """

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Listing reference
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False, index=True)

    # Notification metadata
    notification_type = Column(
        String(50), nullable=False, index=True
    )  # 'new_listing', 'price_drop', etc.
    telegram_message_id = Column(String(100), nullable=True)
    telegram_chat_id = Column(String(100), nullable=False)

    # Status
    status = Column(
        String(20), nullable=False, default="sent", index=True
    )  # 'sent', 'failed', 'acknowledged'
    acknowledged_at = Column(DateTime, nullable=True)  # When user viewed/reacted

    # Error tracking
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)

    # Timestamps
    sent_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # Relationships
    listing = relationship("Listing", back_populates="notifications")

    def __repr__(self) -> str:
        return (
            f"<Notification(id={self.id}, listing_id={self.listing_id}, "
            f"type='{self.notification_type}', status='{self.status}')>"
        )


# Database engine and session factory
def get_engine(database_url: str | None = None, **kwargs) -> Engine:
    """
    Create SQLAlchemy engine with connection pooling.

    Args:
        database_url: PostgreSQL connection URL (defaults to settings.DATABASE_URL)
        **kwargs: Additional engine configuration

    Returns:
        SQLAlchemy Engine instance
    """
    url = database_url or settings.DATABASE_URL

    # Default engine config
    default_config = {
        "poolclass": QueuePool,
        "pool_size": 10,
        "max_overflow": 20,
        "pool_timeout": 30,
        "pool_recycle": 3600,  # Recycle connections after 1 hour
        "pool_pre_ping": True,  # Verify connection health before using
        "echo": settings.LOG_LEVEL == "DEBUG",
        "future": True,  # Enable SQLAlchemy 2.0 features
    }

    # Override with user kwargs
    default_config.update(kwargs)

    # Use NullPool for testing
    if "pytest" in url or kwargs.get("testing", False):
        default_config["poolclass"] = NullPool

    return create_engine(url, **default_config)


def get_session_factory(engine: Engine | None = None) -> sessionmaker:
    """
    Create sessionmaker bound to engine.

    Args:
        engine: SQLAlchemy engine (creates new one if None)

    Returns:
        sessionmaker factory
    """
    if engine is None:
        engine = get_engine()

    return sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )


def init_db(engine: Engine | None = None) -> None:
    """
    Initialize database by creating all tables.

    Args:
        engine: SQLAlchemy engine (creates new one if None)
    """
    if engine is None:
        engine = get_engine()

    Base.metadata.create_all(bind=engine)


def drop_db(engine: Engine | None = None) -> None:
    """
    Drop all database tables (USE WITH CAUTION).

    Args:
        engine: SQLAlchemy engine (creates new one if None)
    """
    if engine is None:
        engine = get_engine()

    Base.metadata.drop_all(bind=engine)


# Singleton instances
_engine = None
_SessionFactory = None


@contextlib.contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Get database session (context manager).

    Usage:
        with get_db_session() as session:
            listings = session.query(Listing).filter_by(is_active=True).all()

    Returns:
        Generator[Session, None, None]: SQLAlchemy Session
    """
    global _engine, _SessionFactory

    if _engine is None:
        _engine = get_engine()

    if _SessionFactory is None:
        _SessionFactory = get_session_factory(_engine)

    session = _SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def health_check() -> bool:
    """
    Check database connectivity.

    Returns:
        True if database is reachable, False otherwise
    """
    try:
        engine = get_engine()
        with engine.connect() as conn:
            from sqlalchemy import text
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error("database_health_check_failed", error=str(e))
        return False
