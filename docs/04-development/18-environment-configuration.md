# Environment Configuration Guide

**Last Updated**: 2025-10-26

---

## Development

```bash
# .env
ENVIRONMENT=development
DEBUG=true
LOG_LEVEL=DEBUG

AI_PROVIDER=lm_studio  # Free local model
DATABASE_URL=postgresql://localhost/lugar_dev
```

**Features**:
- Colored console logs
- Detailed debug output
- Fast iteration

---

## Staging

```bash
# .env
ENVIRONMENT=staging
DEBUG=false
LOG_LEVEL=INFO

AI_PROVIDER=lm_studio
AI_FALLBACK_PROVIDER=anthropic
DATABASE_URL=postgresql://staging-db/lugar
SENTRY_DSN=your_sentry_dsn
```

**Features**:
- JSON logs
- Sentry enabled
- Production-like setup

---

## Production

```bash
# .env
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO

AI_PROVIDER=lm_studio
AI_FALLBACK_PROVIDER=anthropic
DATABASE_URL=postgresql://prod-db/lugar
SENTRY_DSN=your_sentry_dsn
SENTRY_ENVIRONMENT=production
```

**Features**:
- Optimized performance
- Full monitoring
- Error tracking

---

## Related Documentation

- [Environment Variables Reference](../05-deployment/04-environment-variables.md)
