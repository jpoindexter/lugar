# Database Operations Guide

**Last Updated**: 2025-10-26
**Audience**: Developers
**Purpose**: Learn how to use Lugar's database layer effectively

---

## Table of Contents

1. [Introduction](#introduction)
2. [Quick Start](#quick-start)
3. [Session Management](#session-management)
4. [Connection Pooling](#connection-pooling)
5. [Querying Data](#querying-data)
6. [Creating & Updating Records](#creating--updating-records)
7. [Transactions](#transactions)
8. [Health Checks](#health-checks)
9. [Testing](#testing)
10. [Troubleshooting](#troubleshooting)

---

## Introduction

Lugar uses **SQLAlchemy 2.0** with **PostgreSQL** for all data persistence. The database module (`src/database.py`) provides:

- **3 ORM Models**: `Listing`, `ScrapingRun`, `Notification`
- **Connection Pooling**: Efficient database connection management
- **Context Managers**: Automatic transaction handling
- **Health Checks**: Database connectivity verification

**Total Code**: 395 lines in `src/database.py`

---

## Quick Start

### Basic Query

```python
from src.database import get_db_session, Listing

# Query all active listings
with get_db_session() as session:
    listings = session.query(Listing).filter(
        Listing.is_active == True
    ).all()

    for listing in listings:
        print(f"{listing.title} - €{listing.price}/month")
```

### Create a Record

```python
from src.database import get_db_session, Listing

# Create new listing
with get_db_session() as session:
    listing = Listing(
        external_id="idealista-12345",
        source="idealista",
        title="Modern 2BR in Eixample",
        url="https://idealista.com/listing/12345",
        price=1200,
        size=75,
        bedrooms=2,
        neighborhood="Eixample",
        features={"elevator": True, "balcony": True}
    )
    session.add(listing)
    # Automatically committed when context exits successfully
```

### Update a Record

```python
from src.database import get_db_session, Listing

# Update listing
with get_db_session() as session:
    listing = session.query(Listing).filter_by(
        external_id="idealista-12345"
    ).first()

    if listing:
        listing.price = 1150  # Price reduced!
        listing.updated_at = datetime.utcnow()
        # Automatically committed
```

---

## Session Management

### The `get_db_session()` Context Manager

**Location**: `src/database.py`, lines 349-377

**Signature**:
```python
@contextlib.contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Get database session (context manager).

    Returns:
        Generator[Session, None, None]: SQLAlchemy Session
    """
```

**How it works**:
1. Creates or reuses database engine (singleton)
2. Creates or reuses session factory (singleton)
3. Opens new session
4. **Yields** session for your use
5. **Commits** automatically on success
6. **Rolls back** automatically on exception
7. **Closes** session when done

**Key benefits**:
- Automatic commit/rollback
- No session leaks
- Thread-safe
- Idiomatic Python

### Usage Patterns

#### Basic Query (Auto-commit)

```python
with get_db_session() as session:
    results = session.query(Listing).all()
# Session committed and closed here
```

#### Multiple Operations (Single Transaction)

```python
with get_db_session() as session:
    # All operations in one transaction
    listing = Listing(...)
    session.add(listing)

    run = ScrapingRun(...)
    session.add(run)

    # Both committed together
```

#### Manual Transaction Control

```python
with get_db_session() as session:
    try:
        listing = session.query(Listing).get(123)
        listing.price = 1000
        session.flush()  # Write to DB but don't commit yet

        # Do something that might fail
        if listing.price < 500:
            raise ValueError("Price too low")

        # Commit happens automatically
    except ValueError:
        # Rollback happens automatically
        raise
```

#### Nested Sessions (Not Recommended)

```python
# AVOID: Don't nest get_db_session()
with get_db_session() as session1:
    listing = session1.query(Listing).first()

    # BAD: Creates second connection
    with get_db_session() as session2:
        other_listing = session2.query(Listing).get(listing.id)
        # This is inefficient and can cause issues

# GOOD: Reuse the same session
with get_db_session() as session:
    listing = session.query(Listing).first()
    other_listing = session.query(Listing).get(listing.id)
```

---

## Connection Pooling

### Pool Configuration

**Location**: `src/database.py`, lines 262-294

```python
def get_engine(database_url=None, **kwargs):
    """Create SQLAlchemy engine with connection pooling."""

    default_config = {
        "poolclass": QueuePool,
        "pool_size": 10,           # Persistent connections
        "max_overflow": 20,         # Additional connections under load
        "pool_timeout": 30,         # Wait 30s for connection
        "pool_recycle": 3600,       # Recycle connections after 1 hour
        "pool_pre_ping": True,      # Health check before using
        "echo": settings.LOG_LEVEL == "DEBUG",  # SQL logging
        "future": True,             # SQLAlchemy 2.0 features
    }
```

### Pool Behavior

**Persistent Connections**: 10
- Always kept open
- Immediately available
- Recycled every hour

**Overflow Connections**: Up to 20 additional
- Created under heavy load
- Closed when idle
- Total max: 10 + 20 = 30 concurrent connections

**Total Capacity**: 30 connections maximum

### Pool Health Checks

**`pool_pre_ping=True`** means:
- Before using a connection, SQLAlchemy executes `SELECT 1`
- If connection is stale/dead, it's discarded and a new one created
- Prevents "connection lost" errors

**`pool_recycle=3600`** means:
- Connections older than 1 hour are closed and recreated
- Prevents PostgreSQL from closing idle connections
- Ensures fresh connections

### Pool Monitoring

```python
from src.database import get_engine

engine = get_engine()

# View pool status
print(engine.pool.status())
# Output: Pool size: 10  Connections in pool: 7  Current Overflow: 3  Current Checked out connections: 0

# Pool statistics
print(f"Pool size: {engine.pool.size()}")
print(f"Checked out: {engine.pool.checkedout()}")
print(f"Overflow: {engine.pool.overflow()}")
```

### Testing Pool (NullPool)

When testing, the pool is disabled:

```python
# Automatically used when "pytest" in DATABASE_URL
engine = get_engine(testing=True)
# Uses NullPool instead of QueuePool
# Each session gets a new connection
# Prevents test interference
```

---

## Querying Data

### Basic Queries

```python
from src.database import get_db_session, Listing

with get_db_session() as session:
    # Get all listings
    all_listings = session.query(Listing).all()

    # Get first listing
    first_listing = session.query(Listing).first()

    # Get by ID
    listing = session.query(Listing).get(123)

    # Count
    count = session.query(Listing).count()
```

### Filtering

```python
with get_db_session() as session:
    # Filter by equality
    eixample_listings = session.query(Listing).filter(
        Listing.neighborhood == "Eixample"
    ).all()

    # Multiple conditions (AND)
    cheap_large = session.query(Listing).filter(
        Listing.price <= 1200,
        Listing.size >= 70,
        Listing.is_active == True
    ).all()

    # OR conditions
    from sqlalchemy import or_
    good_locations = session.query(Listing).filter(
        or_(
            Listing.neighborhood == "Eixample",
            Listing.neighborhood == "Gràcia"
        )
    ).all()

    # IN clause
    sources = session.query(Listing).filter(
        Listing.source.in_(["idealista", "fotocasa"])
    ).all()

    # LIKE pattern matching
    parking = session.query(Listing).filter(
        Listing.description.ilike("%parking%")
    ).all()
```

### Ordering & Limiting

```python
with get_db_session() as session:
    # Order by price (ascending)
    cheapest = session.query(Listing).order_by(Listing.price).all()

    # Order by score (descending)
    best = session.query(Listing).order_by(
        Listing.ai_score.desc()
    ).all()

    # Multiple order
    sorted_listings = session.query(Listing).order_by(
        Listing.ai_score.desc(),
        Listing.price.asc()
    ).all()

    # Limit results
    top_10 = session.query(Listing).order_by(
        Listing.ai_score.desc()
    ).limit(10).all()

    # Pagination
    page = 2
    per_page = 20
    listings = session.query(Listing).limit(per_page).offset(
        (page - 1) * per_page
    ).all()
```

### JSON Field Queries (PostgreSQL JSONB)

```python
from sqlalchemy.dialects.postgresql import JSONB

with get_db_session() as session:
    # Query JSON field
    with_elevator = session.query(Listing).filter(
        Listing.features["elevator"].astext.cast(Boolean) == True
    ).all()

    # Check JSON key exists
    has_parking_key = session.query(Listing).filter(
        Listing.features.has_key("parking")
    ).all()

    # Contains value
    furnished = session.query(Listing).filter(
        Listing.features["furnished"].astext == "full"
    ).all()
```

### Relationships

```python
with get_db_session() as session:
    # Get listing with notifications (eager loading)
    listing = session.query(Listing).filter_by(id=123).first()

    # Access related notifications
    for notification in listing.notifications:
        print(notification.notification_type, notification.status)

    # Reverse relationship
    notification = session.query(Notification).first()
    print(notification.listing.title)
```

---

## Creating & Updating Records

### Creating Records

```python
from datetime import datetime
from src.database import get_db_session, Listing

with get_db_session() as session:
    listing = Listing(
        # Required fields
        external_id="idealista-98765",
        source="idealista",
        title="Bright 1BR in Gràcia",
        url="https://idealista.com/98765",
        price=950,

        # Optional fields
        size=55,
        bedrooms=1,
        bathrooms=1.0,
        neighborhood="Gràcia",
        address="Carrer de Verdi, 45",
        description="Charming apartment...",

        # JSONB fields
        features={
            "elevator": False,
            "balcony": True,
            "furnished": "partial",
            "pets_allowed": True
        },
        photos=[
            "https://cdn.idealista.com/photo1.jpg",
            "https://cdn.idealista.com/photo2.jpg"
        ],

        # Timestamps set automatically
        first_seen_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )

    session.add(listing)
    # Auto-committed when context exits

    # Get ID after commit
    print(f"Created listing ID: {listing.id}")
```

### Bulk Insert

```python
with get_db_session() as session:
    listings = [
        Listing(external_id=f"test-{i}", source="test", title=f"Listing {i}",
                url=f"http://test.com/{i}", price=1000 + i*100)
        for i in range(100)
    ]

    session.bulk_save_objects(listings)
    # Much faster than individual adds
```

### Updating Records

```python
with get_db_session() as session:
    # Update single record
    listing = session.query(Listing).filter_by(
        external_id="idealista-98765"
    ).first()

    if listing:
        listing.price = 900  # Price reduced
        listing.is_favorited = True
        listing.updated_at = datetime.utcnow()
        # Auto-committed

# Update multiple records
with get_db_session() as session:
    session.query(Listing).filter(
        Listing.source == "idealista",
        Listing.price > 2000
    ).update({
        "is_active": False  # Archive expensive listings
    })
```

### Upsert (Insert or Update)

```python
from sqlalchemy.dialects.postgresql import insert

with get_db_session() as session:
    stmt = insert(Listing).values(
        external_id="idealista-11111",
        source="idealista",
        title="Test Listing",
        url="http://test.com",
        price=1000
    ).on_conflict_do_update(
        index_elements=["external_id"],  # Conflict on external_id
        set_={"price": 950, "updated_at": datetime.utcnow()}  # Update if exists
    )

    session.execute(stmt)
```

### Deleting Records

```python
with get_db_session() as session:
    # Delete single record
    listing = session.query(Listing).get(123)
    if listing:
        session.delete(listing)

    # Delete multiple records
    session.query(Listing).filter(
        Listing.is_active == False,
        Listing.updated_at < some_old_date
    ).delete()
```

---

## Transactions

### Automatic Transactions

The `get_db_session()` context manager handles transactions automatically:

```python
with get_db_session() as session:
    # Transaction starts here

    session.add(listing1)
    session.add(listing2)
    session.add(scraping_run)

    # All committed together (ACID)
# Transaction committed here
```

### Manual Commit/Rollback

```python
with get_db_session() as session:
    listing = Listing(...)
    session.add(listing)

    # Force write to DB (but don't commit yet)
    session.flush()

    # Now listing.id is available
    print(listing.id)

    # Transaction still open, can rollback manually
    if some_condition:
        session.rollback()
        return

    # Auto-commit happens when exiting context
```

### Error Handling

```python
with get_db_session() as session:
    try:
        listing = Listing(...)
        session.add(listing)

        # This might raise an exception
        validate_listing(listing)

        # Commit happens automatically if no exception
    except ValidationError as e:
        # Rollback happens automatically
        logger.error("validation_failed", error=str(e))
        raise
```

### Savepoints (Nested Transactions)

```python
with get_db_session() as session:
    listing1 = Listing(...)
    session.add(listing1)

    # Create savepoint
    savepoint = session.begin_nested()

    try:
        listing2 = Listing(...)  # Might have duplicate external_id
        session.add(listing2)
        savepoint.commit()
    except IntegrityError:
        # Rollback to savepoint (listing1 still saved)
        savepoint.rollback()
        logger.warning("duplicate_listing_skipped")

    # listing1 committed, listing2 skipped
```

---

## Health Checks

### Basic Health Check

**Location**: `src/database.py`, lines 380-393

```python
from src.database import health_check

if health_check():
    print("✅ Database is reachable")
else:
    print("❌ Database is down")
```

**Implementation**:
```python
def health_check() -> bool:
    """Check database connectivity."""
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False
```

### Advanced Health Check

```python
from src.database import get_db_session, Listing

def detailed_health_check():
    """Check database health with table access."""
    try:
        # Check connection
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute("SELECT version()")
            version = result.scalar()
            print(f"PostgreSQL version: {version}")

        # Check table access
        with get_db_session() as session:
            count = session.query(Listing).count()
            print(f"Listings in database: {count}")

        # Check pool status
        print(f"Pool status: {engine.pool.status()}")

        return True
    except Exception as e:
        print(f"Health check failed: {e}")
        return False
```

### Startup Health Check

```python
# In src/main.py or src/scheduler.py
from src.database import health_check
from src.logging_config import get_logger

logger = get_logger(__name__)

# Check database on startup
if not health_check():
    logger.error("database_unavailable", message="Cannot connect to database")
    sys.exit(1)
else:
    logger.info("database_connected", message="Database is healthy")
```

---

## Testing

### Test Database Setup

```python
# tests/conftest.py
import pytest
from src.database import get_engine, init_db, drop_db, Base

@pytest.fixture(scope="session")
def test_engine():
    """Create test database engine."""
    engine = get_engine("postgresql://localhost/lugar_test", testing=True)
    return engine

@pytest.fixture(scope="function")
def test_db(test_engine):
    """Create fresh database for each test."""
    # Create tables
    Base.metadata.create_all(bind=test_engine)

    yield test_engine

    # Drop tables after test
    Base.metadata.drop_all(bind=test_engine)

@pytest.fixture
def session(test_db):
    """Create test session."""
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=test_db)
    session = Session()

    yield session

    session.rollback()
    session.close()
```

### Example Test

```python
from src.database import Listing

def test_create_listing(session):
    """Test creating a listing."""
    listing = Listing(
        external_id="test-123",
        source="test",
        title="Test Listing",
        url="http://test.com",
        price=1000
    )

    session.add(listing)
    session.commit()

    # Query back
    found = session.query(Listing).filter_by(external_id="test-123").first()
    assert found is not None
    assert found.price == 1000
```

### Using NullPool in Tests

```python
# Automatically used when testing=True
engine = get_engine("postgresql://localhost/lugar_test", testing=True)
# Uses NullPool: each session gets a new connection
# Prevents cross-test contamination
```

---

## Troubleshooting

### Connection Pool Exhausted

**Error**: `QueuePool limit of size 10 overflow 20 reached`

**Cause**: Too many concurrent requests

**Solutions**:
```python
# Option 1: Increase pool size
engine = get_engine(pool_size=20, max_overflow=40)

# Option 2: Reduce connection lifetime
engine = get_engine(pool_recycle=1800)  # 30 minutes

# Option 3: Check for session leaks
# Make sure all sessions are closed (use context manager)
```

### Stale Connections

**Error**: `server closed the connection unexpectedly`

**Cause**: PostgreSQL idle timeout

**Solution**: Already handled by `pool_pre_ping=True` and `pool_recycle=3600`

```python
# Connections are health-checked before use
# Connections are recycled every hour
# No action needed
```

### Transaction Deadlocks

**Error**: `deadlock detected`

**Cause**: Two transactions waiting on each other

**Solution**:
```python
# Use retries
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(3), wait=wait_exponential())
def update_listing_with_retry(listing_id, new_price):
    with get_db_session() as session:
        listing = session.query(Listing).get(listing_id)
        listing.price = new_price
```

### Slow Queries

**Symptoms**: Queries taking >1 second

**Diagnosis**:
```python
# Enable SQL logging
import os
os.environ["LOG_LEVEL"] = "DEBUG"

# Restart app, check logs for slow queries
```

**Solutions**:
- Add indexes to frequently queried fields
- Use `filter()` instead of `all()` + Python filtering
- Use pagination for large result sets
- Optimize JOIN operations

---

## Related Documentation

- [Infrastructure Overview](09-infrastructure-overview.md)
- [Database Schema Reference](../02-architecture/04-database-schema.md)
- [Database Models API](../06-api-reference/03-database-models.md)
- [Testing Guide](04-testing.md)

---

**Next Steps**: Read [Structured Logging Guide](11-structured-logging.md) to learn how to log database operations.
