# Database Schema

Complete database design for Lugar, including tables, relationships, and indexes.

## Overview

Lugar uses **PostgreSQL** with a simple, normalized schema optimized for:

- Fast queries on price, neighborhood, and score
- JSON storage for flexible feature lists
- Full history tracking
- Efficient deduplication

---

## Tables

### `listings`

**Purpose**: Store all apartment listings from scraping.

**Schema**:

```sql
CREATE TABLE listings (
    -- Primary Key
    id SERIAL PRIMARY KEY,

    -- External References
    external_id VARCHAR(255) NOT NULL,  -- ID from listing site
    url TEXT NOT NULL UNIQUE,           -- Unique listing URL
    source VARCHAR(50) NOT NULL,        -- 'idealista' | 'fotocasa' | ...

    -- Basic Information
    title VARCHAR(500),
    description TEXT,
    price INTEGER NOT NULL,              -- Monthly rent in EUR
    size INTEGER,                        -- Square meters
    bedrooms INTEGER,
    bathrooms INTEGER,

    -- Location
    neighborhood VARCHAR(200),
    address VARCHAR(500),
    latitude DECIMAL(10, 8),             -- For future map features
    longitude DECIMAL(11, 8),

    -- Building Details
    floor INTEGER,
    has_elevator BOOLEAN DEFAULT FALSE,
    building_type VARCHAR(100),          -- 'flat', 'penthouse', 'studio', etc.
    building_year INTEGER,               -- Year built (if available)

    -- Features (JSON array)
    features JSONB DEFAULT '[]'::jsonb,
    -- Example: ["balcony", "air_conditioning", "parking", "furnished"]

    -- Photos (JSON array of URLs)
    photo_urls JSONB DEFAULT '[]'::jsonb,
    main_photo_url TEXT,

    -- AI Analysis
    ai_score INTEGER,                    -- 0-100
    ai_reasoning TEXT,
    ai_highlights JSONB DEFAULT '[]'::jsonb,
    ai_concerns JSONB DEFAULT '[]'::jsonb,
    ai_analyzed_at TIMESTAMP,

    -- Tracking
    first_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notified_at TIMESTAMP,               -- When user was notified
    is_active BOOLEAN DEFAULT TRUE,      -- False if removed from site

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Constraints
    CONSTRAINT check_price_positive CHECK (price > 0),
    CONSTRAINT check_size_positive CHECK (size IS NULL OR size > 0),
    CONSTRAINT check_ai_score_range CHECK (ai_score IS NULL OR (ai_score >= 0 AND ai_score <= 100))
);
```

**Indexes**:

```sql
-- Unique constraint on URL (deduplication)
CREATE UNIQUE INDEX idx_listings_url ON listings(url);

-- Compound index for source + external_id (efficient dedup check)
CREATE INDEX idx_listings_source_external_id ON listings(source, external_id);

-- Index on neighborhood + price (common filter combination)
CREATE INDEX idx_listings_neighborhood_price ON listings(neighborhood, price);

-- Index on AI score (for finding high-score listings)
CREATE INDEX idx_listings_ai_score ON listings(ai_score) WHERE ai_score IS NOT NULL;

-- Index on first_seen_at (for "recent listings" queries)
CREATE INDEX idx_listings_first_seen ON listings(first_seen_at DESC);

-- Index on is_active (filter out inactive)
CREATE INDEX idx_listings_active ON listings(is_active) WHERE is_active = TRUE;

-- Index on notified_at (find listings already notified)
CREATE INDEX idx_listings_notified ON listings(notified_at) WHERE notified_at IS NOT NULL;

-- GIN index on features JSONB (for feature searches)
CREATE INDEX idx_listings_features ON listings USING GIN (features);
```

**Example Row**:

```json
{
  "id": 12345,
  "external_id": "108429123",
  "url": "https://www.idealista.com/inmueble/108429123/",
  "source": "idealista",
  "title": "Bonito piso en el Eixample, cerca del metro",
  "description": "Apartment with 1 bedroom and 1 bathroom in excellent condition...",
  "price": 1150,
  "size": 55,
  "bedrooms": 1,
  "bathrooms": 1,
  "neighborhood": "Eixample",
  "address": "Carrer de Aragó, 234",
  "latitude": 41.3926,
  "longitude": 2.1646,
  "floor": 3,
  "has_elevator": true,
  "building_type": "flat",
  "features": ["balcony", "air_conditioning", "furnished", "washing_machine"],
  "photo_urls": ["https://img4.idealista.com/blur/WEB_LISTING/0/id..."],
  "main_photo_url": "https://img4.idealista.com/blur/WEB_LISTING/0/id...",
  "ai_score": 82,
  "ai_reasoning": "Great location on quiet street near metro. Well-maintained building...",
  "ai_highlights": ["Quiet street", "Close to metro", "Good natural light"],
  "ai_concerns": ["Slightly small", "No parking"],
  "ai_analyzed_at": "2025-10-25T10:30:00Z",
  "first_seen_at": "2025-10-25T10:15:00Z",
  "last_seen_at": "2025-10-25T10:15:00Z",
  "notified_at": "2025-10-25T10:31:00Z",
  "is_active": true,
  "created_at": "2025-10-25T10:15:00Z",
  "updated_at": "2025-10-25T10:31:00Z"
}
```

---

### `app_state` (Optional)

**Purpose**: Store application-level state (notification status, last scrape time, etc.)

**Schema**:

```sql
CREATE TABLE app_state (
    key VARCHAR(100) PRIMARY KEY,
    value JSONB NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Example Rows**:

```sql
INSERT INTO app_state (key, value) VALUES
  ('notification_status', '"active"'),
  ('last_scrape_time', '"2025-10-25T10:15:00Z"'),
  ('scrape_stats', '{"idealista": 25, "fotocasa": 18}');
```

**Alternative**: Store state in Redis or config file for simplicity.

---

### `scrape_logs` (Optional)

**Purpose**: Track scraping activity for debugging and monitoring.

**Schema**:

```sql
CREATE TABLE scrape_logs (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,         -- 'success' | 'failure' | 'partial'
    listings_found INTEGER DEFAULT 0,
    error_message TEXT,
    duration_ms INTEGER,                 -- How long scrape took
    started_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scrape_logs_source_started ON scrape_logs(source, started_at DESC);
```

**Example Row**:

```json
{
  "id": 1,
  "source": "idealista",
  "status": "success",
  "listings_found": 25,
  "error_message": null,
  "duration_ms": 12450,
  "started_at": "2025-10-25T10:15:00Z",
  "completed_at": "2025-10-25T10:15:12Z"
}
```

**Alternative**: Use structured logging to file instead of database table.

---

### `user_actions` (Optional - for web dashboard)

**Purpose**: Track user interactions with listings.

**Schema**:

```sql
CREATE TABLE user_actions (
    id SERIAL PRIMARY KEY,
    listing_id INTEGER REFERENCES listings(id) ON DELETE CASCADE,
    action VARCHAR(50) NOT NULL,         -- 'saved' | 'hidden' | 'visited'
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_user_actions_listing ON user_actions(listing_id, action);
CREATE INDEX idx_user_actions_created ON user_actions(created_at DESC);
```

**Note**: Not needed for MVP (Telegram-only). Add when building web dashboard.

---

## Relationships

For MVP, we have a simple, flat schema with no foreign keys. Future versions may add:

```
users (1) ─────── (many) user_actions
                      │
                      │ (many)
                      ▼
                  listings (1)
                      │
                      │ (many)
                      ▼
                  listing_photos (optional separate table)
```

---

## Queries

### Common Query Patterns

**Find New Listings Since Last Check**:

```sql
SELECT * FROM listings
WHERE first_seen_at > (
    SELECT value::timestamp
    FROM app_state
    WHERE key = 'last_scrape_time'
)
ORDER BY first_seen_at DESC;
```

**Find High-Score Un-Notified Listings**:

```sql
SELECT * FROM listings
WHERE ai_score >= 70
  AND notified_at IS NULL
  AND is_active = TRUE
ORDER BY ai_score DESC, first_seen_at DESC;
```

**Search by Neighborhood and Price**:

```sql
SELECT * FROM listings
WHERE neighborhood = 'Eixample'
  AND price BETWEEN 800 AND 1400
  AND is_active = TRUE
ORDER BY ai_score DESC NULLS LAST, first_seen_at DESC
LIMIT 50;
```

**Find Listings with Specific Feature**:

```sql
SELECT * FROM listings
WHERE features @> '["balcony"]'::jsonb
  AND is_active = TRUE;
```

**Get Daily Stats**:

```sql
SELECT
    source,
    COUNT(*) as total_listings,
    AVG(price) as avg_price,
    AVG(ai_score) FILTER (WHERE ai_score IS NOT NULL) as avg_score
FROM listings
WHERE first_seen_at::date = CURRENT_DATE
GROUP BY source;
```

**Archive Old Listings**:

```sql
UPDATE listings
SET is_active = FALSE
WHERE last_seen_at < CURRENT_TIMESTAMP - INTERVAL '7 days'
  AND is_active = TRUE;
```

---

## Migrations

We use **Alembic** for database migrations.

### Initial Migration

**File**: `migrations/versions/001_initial_schema.py`

```python
"""Initial schema

Revision ID: 001
Revises:
Create Date: 2025-10-25
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

def upgrade():
    # Create listings table
    op.create_table(
        'listings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('external_id', sa.String(255), nullable=False),
        sa.Column('url', sa.Text(), nullable=False),
        sa.Column('source', sa.String(50), nullable=False),
        sa.Column('title', sa.String(500)),
        sa.Column('description', sa.Text()),
        sa.Column('price', sa.Integer(), nullable=False),
        sa.Column('size', sa.Integer()),
        sa.Column('bedrooms', sa.Integer()),
        sa.Column('bathrooms', sa.Integer()),
        sa.Column('neighborhood', sa.String(200)),
        sa.Column('address', sa.String(500)),
        sa.Column('latitude', sa.Numeric(10, 8)),
        sa.Column('longitude', sa.Numeric(11, 8)),
        sa.Column('floor', sa.Integer()),
        sa.Column('has_elevator', sa.Boolean(), default=False),
        sa.Column('building_type', sa.String(100)),
        sa.Column('features', JSONB, default='[]'),
        sa.Column('photo_urls', JSONB, default='[]'),
        sa.Column('main_photo_url', sa.Text()),
        sa.Column('ai_score', sa.Integer()),
        sa.Column('ai_reasoning', sa.Text()),
        sa.Column('ai_highlights', JSONB, default='[]'),
        sa.Column('ai_concerns', JSONB, default='[]'),
        sa.Column('ai_analyzed_at', sa.DateTime()),
        sa.Column('first_seen_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('last_seen_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('notified_at', sa.DateTime()),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('price > 0', name='check_price_positive'),
        sa.CheckConstraint('size IS NULL OR size > 0', name='check_size_positive'),
        sa.CheckConstraint('ai_score IS NULL OR (ai_score >= 0 AND ai_score <= 100)', name='check_ai_score_range')
    )

    # Create indexes
    op.create_index('idx_listings_url', 'listings', ['url'], unique=True)
    op.create_index('idx_listings_source_external_id', 'listings', ['source', 'external_id'])
    op.create_index('idx_listings_neighborhood_price', 'listings', ['neighborhood', 'price'])
    op.create_index('idx_listings_ai_score', 'listings', ['ai_score'], postgresql_where=sa.text('ai_score IS NOT NULL'))
    op.create_index('idx_listings_first_seen', 'listings', [sa.text('first_seen_at DESC')])
    op.create_index('idx_listings_active', 'listings', ['is_active'], postgresql_where=sa.text('is_active = TRUE'))
    op.create_index('idx_listings_notified', 'listings', ['notified_at'], postgresql_where=sa.text('notified_at IS NOT NULL'))
    op.create_index('idx_listings_features', 'listings', ['features'], postgresql_using='gin')

def downgrade():
    op.drop_table('listings')
```

### Running Migrations

```bash
# Create a new migration
alembic revision -m "description of change"

# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Show current version
alembic current

# Show migration history
alembic history
```

---

## Data Types

### Why These Choices?

**INTEGER for price/size**:

- Simple, fast comparisons
- No floating point errors
- Store cents if needed: `price * 100`

**JSONB for features**:

- Flexible (features vary by listing)
- Queryable with `@>` operator
- Indexed with GIN
- No need for separate `features` table

**TEXT for URLs**:

- No length limit
- Some URLs can be very long

**TIMESTAMP without timezone**:

- Store all times in UTC
- Convert to local timezone in application

**VARCHAR with limits**:

- Prevents unexpectedly large values
- Better database performance

---

## Performance Optimization

### Query Performance

**Problem**: Searching large datasets is slow

**Solutions**:

1. **Composite Indexes**:

   ```sql
   CREATE INDEX idx_neighborhood_price_score
   ON listings(neighborhood, price, ai_score DESC NULLS LAST)
   WHERE is_active = TRUE;
   ```

2. **Partial Indexes**: Index only active listings

   ```sql
   CREATE INDEX idx_active_high_score
   ON listings(ai_score DESC)
   WHERE is_active = TRUE AND ai_score >= 70;
   ```

3. **Covering Indexes**: Include frequently selected columns

   ```sql
   CREATE INDEX idx_listings_search
   ON listings(neighborhood, price)
   INCLUDE (title, size, ai_score);
   ```

### Insert Performance

**Problem**: Many inserts during scraping

**Solutions**:

1. **Batch Inserts**:

   ```python
   db.bulk_insert_mappings(Listing, listing_dicts)
   ```

2. **Disable Triggers** (if any) during bulk import

3. **Use COPY** for very large imports:

   ```sql
   COPY listings FROM '/path/to/data.csv' WITH CSV HEADER;
   ```

### Storage Optimization

**Problem**: Database grows too large

**Solutions**:

1. **Archive Old Listings**: Move to separate table or delete

2. **Compress JSON**: PostgreSQL automatically compresses JSONB

3. **Limit Photo URLs**: Store only first 3 photos

4. **Partitioning** (if millions of listings):

   ```sql
   CREATE TABLE listings_2025_10 PARTITION OF listings
   FOR VALUES FROM ('2025-10-01') TO ('2025-11-01');
   ```

---

## Backup Strategy

### Daily Backups

```bash
# Full backup
pg_dump -Fc lugar > backups/lugar_$(date +%Y%m%d).dump

# Restore
pg_restore -d lugar backups/lugar_20251025.dump
```

### Continuous Backup

**Option 1: PostgreSQL WAL archiving**

**Option 2: Cloud provider automated backups**

- Railway: Automatic daily backups
- Render: Automatic daily backups
- AWS RDS: Automated backups with point-in-time recovery

---

## Database Management

### View Table Size

```sql
SELECT
    table_name,
    pg_size_pretty(pg_total_relation_size(table_name::regclass)) as size
FROM (
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'public'
) t
ORDER BY pg_total_relation_size(table_name::regclass) DESC;
```

### View Index Usage

```sql
SELECT
    schemaname,
    tablename,
    indexname,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes
WHERE schemaname = 'public'
ORDER BY idx_scan DESC;
```

### Vacuum and Analyze

```bash
# Regular maintenance
VACUUM ANALYZE listings;

# Full vacuum (reclaims more space)
VACUUM FULL listings;

# Auto-vacuum settings (postgresql.conf)
autovacuum = on
autovacuum_vacuum_scale_factor = 0.1
```

---

## Next Steps

- [Explore Features](../03-features/README.md)
- [Development Setup](../04-development/01-local-setup.md)
- [Start Scraping](../03-features/01-scrapers.md)

---

[← Back: Data Flow](./03-data-flow.md) | [Up: Architecture](./README.md) | [Next: Features →](../03-features/README.md)
