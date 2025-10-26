"""
Prometheus metrics for Lugar.

This module defines and exports metrics for monitoring:
- Scraping performance
- AI processing
- Notification delivery
- System health
"""

from prometheus_client import Counter, Gauge, Histogram


# ==================
# Scraping Metrics
# ==================

scraping_runs_total = Counter(
    "lugar_scraping_runs_total",
    "Total number of scraping runs",
    ["source", "status"]  # labels: idealista/fotocasa, success/failed
)

scraping_duration_seconds = Histogram(
    "lugar_scraping_duration_seconds",
    "Time spent scraping",
    ["source"],
    buckets=[5, 10, 30, 60, 120, 300]  # 5s, 10s, 30s, 1m, 2m, 5m
)

listings_scraped_total = Counter(
    "lugar_listings_scraped_total",
    "Total number of listings scraped",
    ["source", "status"]  # new/updated/duplicate
)

scraping_errors_total = Counter(
    "lugar_scraping_errors_total",
    "Total number of scraping errors",
    ["source", "error_type"]
)

scraping_pages_total = Counter(
    "lugar_scraping_pages_total",
    "Total number of pages scraped",
    ["source"]
)

# ==================
# AI Processing Metrics
# ==================

ai_requests_total = Counter(
    "lugar_ai_requests_total",
    "Total number of AI API requests",
    ["provider", "model", "operation"]  # anthropic/openai, model-name, filter/analyze
)

ai_tokens_used_total = Counter(
    "lugar_ai_tokens_used_total",
    "Total number of AI tokens consumed",
    ["provider", "model", "token_type"]  # input/output tokens
)

ai_cost_usd_total = Counter(
    "lugar_ai_cost_usd_total",
    "Total cost of AI API calls in USD",
    ["provider", "model"]
)

ai_request_duration_seconds = Histogram(
    "lugar_ai_request_duration_seconds",
    "Time spent on AI requests",
    ["provider", "operation"],
    buckets=[0.5, 1, 2, 5, 10, 30]
)

ai_score_distribution = Histogram(
    "lugar_ai_score_distribution",
    "Distribution of AI match scores",
    buckets=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
)

ai_errors_total = Counter(
    "lugar_ai_errors_total",
    "Total number of AI errors",
    ["provider", "error_type"]
)

# ==================
# Notification Metrics
# ==================

notifications_sent_total = Counter(
    "lugar_notifications_sent_total",
    "Total number of notifications sent",
    ["type", "status"]  # new_listing/price_drop, sent/failed
)

notification_delivery_duration_seconds = Histogram(
    "lugar_notification_delivery_duration_seconds",
    "Time to deliver notification",
    buckets=[0.1, 0.5, 1, 2, 5, 10]
)

notifications_acknowledged_total = Counter(
    "lugar_notifications_acknowledged_total",
    "Total number of acknowledged notifications",
    ["type"]
)

notification_errors_total = Counter(
    "lugar_notification_errors_total",
    "Total number of notification errors",
    ["error_type"]
)

# ==================
# Listing Metrics
# ==================

active_listings_gauge = Gauge(
    "lugar_active_listings",
    "Current number of active listings",
    ["source"]
)

favorited_listings_gauge = Gauge(
    "lugar_favorited_listings",
    "Current number of favorited listings"
)

listings_by_score_gauge = Gauge(
    "lugar_listings_by_score",
    "Number of listings by score bucket",
    ["score_bucket"]  # 0-20, 20-40, 40-60, 60-80, 80-100
)

price_distribution = Histogram(
    "lugar_listing_price_eur",
    "Distribution of listing prices",
    buckets=[500, 800, 1000, 1200, 1500, 2000, 3000, 5000]
)

size_distribution = Histogram(
    "lugar_listing_size_sqm",
    "Distribution of listing sizes",
    buckets=[30, 40, 50, 60, 70, 80, 100, 120, 150]
)

# ==================
# Database Metrics
# ==================

db_queries_total = Counter(
    "lugar_db_queries_total",
    "Total number of database queries",
    ["operation", "table"]  # select/insert/update/delete
)

db_query_duration_seconds = Histogram(
    "lugar_db_query_duration_seconds",
    "Time spent on database queries",
    ["operation", "table"],
    buckets=[0.001, 0.005, 0.01, 0.05, 0.1, 0.5, 1]
)

db_connections_active = Gauge(
    "lugar_db_connections_active",
    "Number of active database connections"
)

db_errors_total = Counter(
    "lugar_db_errors_total",
    "Total number of database errors",
    ["error_type"]
)

# ==================
# System Health Metrics
# ==================

system_uptime_seconds = Gauge(
    "lugar_system_uptime_seconds",
    "System uptime in seconds"
)

last_scraping_run_timestamp = Gauge(
    "lugar_last_scraping_run_timestamp",
    "Timestamp of last scraping run",
    ["source"]
)

cache_hits_total = Counter(
    "lugar_cache_hits_total",
    "Total number of cache hits",
    ["cache_type"]  # redis/disk
)

cache_misses_total = Counter(
    "lugar_cache_misses_total",
    "Total number of cache misses",
    ["cache_type"]
)

# ==================
# Helper Functions
# ==================


def record_scraping_run(source: str, duration: float, success: bool, listings: int, pages: int):
    """
    Record metrics for a scraping run.

    Args:
        source: Scraper source name
        duration: Duration in seconds
        success: Whether the run succeeded
        listings: Number of listings found
        pages: Number of pages scraped
    """
    status = "success" if success else "failed"
    scraping_runs_total.labels(source=source, status=status).inc()
    scraping_duration_seconds.labels(source=source).observe(duration)
    scraping_pages_total.labels(source=source).inc(pages)
    last_scraping_run_timestamp.labels(source=source).set_to_current_time()


def record_ai_request(provider: str, model: str, operation: str, duration: float, tokens_in: int, tokens_out: int, cost: float):
    """
    Record metrics for an AI API request.

    Args:
        provider: AI provider (anthropic/openai)
        model: Model name
        operation: Operation type (filter/analyze)
        duration: Duration in seconds
        tokens_in: Input tokens used
        tokens_out: Output tokens used
        cost: Cost in USD
    """
    ai_requests_total.labels(provider=provider, model=model, operation=operation).inc()
    ai_request_duration_seconds.labels(provider=provider, operation=operation).observe(duration)
    ai_tokens_used_total.labels(provider=provider, model=model, token_type="input").inc(tokens_in)
    ai_tokens_used_total.labels(provider=provider, model=model, token_type="output").inc(tokens_out)
    ai_cost_usd_total.labels(provider=provider, model=model).inc(cost)


def record_notification(notification_type: str, success: bool, duration: float):
    """
    Record metrics for a notification.

    Args:
        notification_type: Type of notification
        success: Whether notification was sent successfully
        duration: Time to deliver in seconds
    """
    status = "sent" if success else "failed"
    notifications_sent_total.labels(type=notification_type, status=status).inc()
    notification_delivery_duration_seconds.observe(duration)


def update_listing_gauges(active_by_source: dict, favorited: int, by_score: dict):
    """
    Update gauge metrics for listings.

    Args:
        active_by_source: Dict of {source: count}
        favorited: Number of favorited listings
        by_score: Dict of {score_bucket: count}
    """
    for source, count in active_by_source.items():
        active_listings_gauge.labels(source=source).set(count)

    favorited_listings_gauge.set(favorited)

    for bucket, count in by_score.items():
        listings_by_score_gauge.labels(score_bucket=bucket).set(count)


def record_listing(price: int, size: int, score: int):
    """
    Record metrics for a new listing.

    Args:
        price: Monthly rent in EUR
        size: Size in square meters
        score: AI match score (0-100)
    """
    if price:
        price_distribution.observe(price)
    if size:
        size_distribution.observe(size)
    if score is not None:
        ai_score_distribution.observe(score)
