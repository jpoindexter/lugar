"""
Sentry error tracking configuration for Lugar.

This module configures Sentry for:
- Automatic error capture and reporting
- Performance monitoring
- Release tracking
- User context
"""


import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.httpx import HttpxIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

from src.config import settings


def init_sentry() -> None:
    """
    Initialize Sentry SDK with all integrations.

    Only initializes if SENTRY_DSN is configured.
    """
    if not settings.SENTRY_DSN:
        return

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.SENTRY_ENVIRONMENT,
        traces_sample_rate=settings.SENTRY_TRACES_SAMPLE_RATE,

        # Integrations
        integrations=[
            # FastAPI integration (for API errors)
            FastApiIntegration(transaction_style="endpoint"),

            # HTTP client integration (track external API calls)
            HttpxIntegration(),

            # SQLAlchemy integration (database errors)
            SqlalchemyIntegration(),

            # Logging integration (capture ERROR and CRITICAL logs)
            LoggingIntegration(
                level=None,  # Capture all log levels
                event_level="ERROR"  # Only send ERROR+ to Sentry as events
            ),
        ],

        # Performance monitoring
        enable_tracing=True,

        # Additional options
        attach_stacktrace=True,  # Include stack traces
        send_default_pii=False,  # Don't send personally identifiable info
        max_breadcrumbs=50,  # Number of breadcrumbs to keep

        # Sampling rules
        before_send=before_send_event,
        before_send_transaction=before_send_transaction,
    )


def before_send_event(event: dict, hint: dict) -> dict | None:
    """
    Filter/modify events before sending to Sentry.

    Args:
        event: Sentry event data
        hint: Additional context about the event

    Returns:
        Modified event dict, or None to drop the event
    """
    # Drop events from specific modules if needed
    if "exc_info" in hint:
        exc_type, exc_value, tb = hint["exc_info"]

        # Don't send connection errors (likely transient)
        if exc_type.__name__ in ["ConnectionError", "TimeoutError"]:
            return None

    # Add custom context
    event.setdefault("contexts", {})
    event["contexts"]["lugar"] = {
        "environment": settings.ENVIRONMENT,
        "debug": settings.DEBUG,
    }

    return event


def before_send_transaction(event: dict, hint: dict) -> dict | None:
    """
    Filter/modify transactions before sending to Sentry.

    Args:
        event: Sentry transaction data
        hint: Additional context

    Returns:
        Modified event dict, or None to drop the transaction
    """
    # Drop health check transactions
    if event.get("transaction") == "/health":
        return None

    return event


def capture_scraping_error(
    source: str,
    error: Exception,
    url: str | None = None,
    **extra_context
) -> None:
    """
    Capture a scraping error with context.

    Args:
        source: Scraper source name
        error: Exception that occurred
        url: URL being scraped (if applicable)
        **extra_context: Additional context to attach
    """
    with sentry_sdk.push_scope() as scope:
        scope.set_tag("scraper_source", source)
        scope.set_context("scraping", {
            "source": source,
            "url": url,
            **extra_context
        })
        sentry_sdk.capture_exception(error)


def capture_ai_error(
    listing_id: int,
    error: Exception,
    operation: str = "filtering",
    **extra_context
) -> None:
    """
    Capture an AI processing error with context.

    Args:
        listing_id: Listing ID being processed
        error: Exception that occurred
        operation: AI operation (filtering, analyzing, etc.)
        **extra_context: Additional context
    """
    with sentry_sdk.push_scope() as scope:
        scope.set_tag("ai_operation", operation)
        scope.set_context("ai_processing", {
            "listing_id": listing_id,
            "operation": operation,
            **extra_context
        })
        sentry_sdk.capture_exception(error)


def capture_notification_error(
    listing_id: int,
    error: Exception,
    chat_id: str | None = None,
    **extra_context
) -> None:
    """
    Capture a notification error with context.

    Args:
        listing_id: Listing ID for notification
        error: Exception that occurred
        chat_id: Telegram chat ID
        **extra_context: Additional context
    """
    with sentry_sdk.push_scope() as scope:
        scope.set_tag("notification_type", "telegram")
        scope.set_context("notification", {
            "listing_id": listing_id,
            "chat_id": chat_id,
            **extra_context
        })
        sentry_sdk.capture_exception(error)


def capture_database_error(
    operation: str,
    error: Exception,
    table: str | None = None,
    **extra_context
) -> None:
    """
    Capture a database error with context.

    Args:
        operation: Database operation (insert, update, query, etc.)
        error: Exception that occurred
        table: Database table name
        **extra_context: Additional context
    """
    with sentry_sdk.push_scope() as scope:
        scope.set_tag("db_operation", operation)
        if table:
            scope.set_tag("db_table", table)
        scope.set_context("database", {
            "operation": operation,
            "table": table,
            **extra_context
        })
        sentry_sdk.capture_exception(error)


def set_user_context(user_id: str | None = None, **user_data) -> None:
    """
    Set user context for Sentry events.

    Args:
        user_id: User identifier
        **user_data: Additional user data (email, username, etc.)
    """
    sentry_sdk.set_user({
        "id": user_id,
        **user_data
    })


def add_breadcrumb(
    message: str,
    category: str = "default",
    level: str = "info",
    **data
) -> None:
    """
    Add a breadcrumb for debugging.

    Breadcrumbs are included with error reports to show what happened before the error.

    Args:
        message: Breadcrumb message
        category: Category (http, db, navigation, etc.)
        level: Severity (debug, info, warning, error)
        **data: Additional structured data
    """
    sentry_sdk.add_breadcrumb(
        message=message,
        category=category,
        level=level,
        data=data,
    )


def start_transaction(name: str, op: str = "task") -> sentry_sdk.tracing.Transaction:
    """
    Start a Sentry transaction for performance monitoring.

    Args:
        name: Transaction name
        op: Operation type (task, http, db, etc.)

    Returns:
        Transaction object (use as context manager)

    Example:
        with start_transaction("scrape_idealista", "task") as transaction:
            # Do work
            transaction.set_tag("source", "idealista")
    """
    return sentry_sdk.start_transaction(name=name, op=op)


def start_span(operation: str, description: str | None = None) -> sentry_sdk.tracing.Span:
    """
    Start a Sentry span within a transaction.

    Args:
        operation: Operation name (http.request, db.query, etc.)
        description: Human-readable description

    Returns:
        Span object (use as context manager)

    Example:
        with start_transaction("scrape_idealista"):
            with start_span("http.request", "Fetch search page"):
                response = httpx.get(url)
    """
    return sentry_sdk.start_span(op=operation, description=description)


# Initialize Sentry on module import
init_sentry()
