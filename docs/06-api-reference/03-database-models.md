# Database Models Reference

**Last Updated**: 2025-10-26

---

## Listing Model

**Table**: `listings`

**Key Fields**:

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| external_id | String(255) | Unique ID from source |
| source | String(50) | "idealista", "fotocasa" |
| title | String(500) | Listing title |
| url | Text | Full listing URL |
| price | Integer | Monthly rent (EUR) |
| size | Integer | Square meters |
| bedrooms | Integer | Number of bedrooms |
| neighborhood | String(200) | Barcelona neighborhood |
| features | JSONB | Feature dictionary |
| ai_score | Integer | AI score (0-100) |
| is_active | Boolean | Still available |
| first_seen_at | DateTime | First scraped |

**Methods**:
```python
listing.to_dict()  # Convert to dictionary
```

---

## ScrapingRun Model

**Table**: `scraping_runs`

**Key Fields**:

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| source | String(50) | Scraper source |
| started_at | DateTime | Start time |
| completed_at | DateTime | End time |
| listings_found | Integer | New listings |
| pages_scraped | Integer | Pages processed |
| status | String(20) | "success" or "failed" |

---

## Notification Model

**Table**: `notifications`

**Key Fields**:

| Field | Type | Description |
|-------|------|-------------|
| id | Integer | Primary key |
| listing_id | Integer | Foreign key to listing |
| notification_type | String(50) | "telegram", "email" |
| status | String(20) | "sent", "failed" |
| sent_at | DateTime | Sent timestamp |

---

## Related Documentation

- [Database Operations Guide](../04-development/10-database-operations.md)
- [Database Schema](../02-architecture/04-database-schema.md)
