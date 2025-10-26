# API Reference

API documentation for Lugar.

## Overview

Lugar exposes several APIs:

1. **Internal REST API** (FastAPI) - Used by future web dashboard
2. **Telegram Bot Commands** - Primary user interface
3. **Webhooks** - Event notifications to external services

## Documentation

### REST API

- [REST API Reference](./01-rest-api.md)
- Internal API, not exposed externally in MVP
- Future: OpenAPI/Swagger docs at `/docs`

### Telegram Commands

- [Telegram Commands Reference](./02-telegram-commands.md)
- Complete list of all bot commands
- Usage examples and parameters

### Webhooks

- [Webhooks Reference](./03-webhooks.md)
- Event types and payloads
- How to configure custom webhooks

## Quick Reference

### Most Used Telegram Commands

```
/status    - System status
/pause     - Pause notifications
/resume    - Resume notifications
/recent    - Show recent listings
/favorites - Show favorites
/help      - Show all commands
```

### Webhook Events

```
new_match       - New listing matched criteria
price_drop      - Existing listing price dropped
status_change   - Listing status changed (rented, etc.)
system_error    - System encountered error
```

## Next Steps

- [Telegram Commands](./02-telegram-commands.md)
- [Webhooks](./03-webhooks.md)
- [Telegram Bot Feature Docs](../03-features/03-telegram-bot.md)
