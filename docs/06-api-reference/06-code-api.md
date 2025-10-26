# Code API Reference

**Last Updated**: 2025-10-26

---

## Core Functions

### Database

```python
from src.database import get_db_session, Listing, health_check

# Get session
with get_db_session() as session:
    listings = session.query(Listing).all()

# Health check
if health_check():
    print("Database OK")
```

### AI Client

```python
from src.ai.client import get_ai_client

client = get_ai_client()
response = client.complete("Hello")
```

### Logging

```python
from src.logging_config import get_logger

logger = get_logger(__name__)
logger.info("event", key="value")
```

### Configuration

```python
from src.config import settings, preferences

print(settings.AI_PROVIDER)
print(preferences.price_max)
```

---

## Related Documentation

- [Infrastructure Overview](../04-development/09-infrastructure-overview.md)
