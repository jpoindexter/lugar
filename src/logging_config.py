"""
Structured logging configuration for Lugar.

This module sets up structlog for JSON-formatted structured logging with:
- Consistent log formatting across all modules
- Request ID tracking
- Performance metrics
- Integration with Sentry
"""

import logging
import sys
from typing import Any

import structlog
from structlog.stdlib import BoundLogger

from src.config import settings


def setup_logging() -> None:
    """
    Configure structured logging for the application.

    Sets up structlog with JSON output, timestamps, and proper log levels.
    Also configures standard library logging to work with structlog.
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.LOG_LEVEL.upper()),
    )

    # Shared processors for all log entries
    shared_processors = [
        # Add log level name (e.g. "info", "error")
        structlog.stdlib.add_log_level,
        # Add logger name
        structlog.stdlib.add_logger_name,
        # Add timestamp
        structlog.processors.TimeStamper(fmt="iso"),
        # Add exception info if present
        structlog.processors.format_exc_info,
        # Add stack info if requested
        structlog.processors.StackInfoRenderer(),
    ]

    # Development vs Production formatting
    if settings.DEBUG or settings.ENVIRONMENT == "development":
        # Human-readable colored output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True)
        ]
    else:
        # JSON output for production (better for log aggregation)
        processors = shared_processors + [
            structlog.processors.JSONRenderer()
        ]

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> BoundLogger:
    """
    Get a structured logger instance.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Configured structlog logger

    Example:
        logger = get_logger(__name__)
        logger.info("scraping_started", source="idealista", url="...")
    """
    return structlog.get_logger(name)


def log_function_call(logger: BoundLogger, func_name: str, **kwargs: Any) -> None:
    """
    Log a function call with context.

    Args:
        logger: Structlog logger
        func_name: Name of the function being called
        **kwargs: Additional context to log
    """
    logger.info(
        "function_called",
        function=func_name,
        **kwargs
    )


def log_scraping_event(
    logger: BoundLogger,
    event: str,
    source: str,
    **kwargs: Any
) -> None:
    """
    Log a scraping event with standardized fields.

    Args:
        logger: Structlog logger
        event: Event type (started, completed, failed, etc.)
        source: Scraper source name
        **kwargs: Additional context
    """
    logger.info(
        f"scraping_{event}",
        event_type="scraping",
        source=source,
        **kwargs
    )


def log_ai_event(
    logger: BoundLogger,
    event: str,
    listing_id: int,
    **kwargs: Any
) -> None:
    """
    Log an AI processing event.

    Args:
        logger: Structlog logger
        event: Event type (filtering, analyzing, etc.)
        listing_id: Listing being processed
        **kwargs: Additional context (score, tokens used, etc.)
    """
    logger.info(
        f"ai_{event}",
        event_type="ai",
        listing_id=listing_id,
        **kwargs
    )


def log_notification_event(
    logger: BoundLogger,
    event: str,
    listing_id: int,
    **kwargs: Any
) -> None:
    """
    Log a notification event.

    Args:
        logger: Structlog logger
        event: Event type (sent, failed, acknowledged, etc.)
        listing_id: Listing related to notification
        **kwargs: Additional context
    """
    logger.info(
        f"notification_{event}",
        event_type="notification",
        listing_id=listing_id,
        **kwargs
    )


def log_performance_metric(
    logger: BoundLogger,
    operation: str,
    duration_ms: float,
    **kwargs: Any
) -> None:
    """
    Log a performance metric.

    Args:
        logger: Structlog logger
        operation: Operation name
        duration_ms: Duration in milliseconds
        **kwargs: Additional context
    """
    logger.info(
        "performance_metric",
        event_type="performance",
        operation=operation,
        duration_ms=duration_ms,
        **kwargs
    )


class LogContext:
    """
    Context manager for adding temporary log context.

    Example:
        logger = get_logger(__name__)
        with LogContext(logger, request_id="abc123", user_id=42):
            logger.info("processing_request")  # Includes request_id and user_id
    """

    def __init__(self, logger: BoundLogger, **context: Any):
        self.logger = logger
        self.context = context
        self._bound_logger: BoundLogger = None

    def __enter__(self) -> BoundLogger:
        self._bound_logger = self.logger.bind(**self.context)
        return self._bound_logger

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass


# Log levels as constants for convenience
DEBUG = logging.DEBUG
INFO = logging.INFO
WARNING = logging.WARNING
ERROR = logging.ERROR
CRITICAL = logging.CRITICAL


# Initialize logging on module import
setup_logging()
