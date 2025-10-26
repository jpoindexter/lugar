# AI Error Handling Guide

**Last Updated**: 2025-10-26

---

## Automatic Fallback

When LM Studio fails, the AI client automatically falls back to Anthropic:

```
1. Try LM Studio
   ↓ (ConnectionError)
2. Log warning
3. Try Anthropic
   ↓ (Success)
4. Return result
```

---

## Error Types

### Connection Errors

**Cause**: LM Studio not running

**Handling**: Automatic fallback to Anthropic

```python
# Automatic - no code needed
response = client.complete(prompt)
# Falls back if LM Studio down
```

### API Errors

**Cause**: Invalid API key, rate limit

**Handling**: Exception raised

```python
try:
    response = client.complete(prompt)
except Exception as e:
    logger.error("ai_failed", error=str(e))
    # Handle error
```

---

## Monitoring Failures

### Logs

```
[warning] ai_request_failed_trying_fallback provider=lm_studio error="Connection refused"
[info] ai_request_fallback provider=anthropic
[info] ai_request_fallback_success cost=0.0005
```

### Metrics

```prometheus
# Error count by provider
lugar_ai_errors_total{provider="lm_studio",error_type="ConnectionError"}
```

---

## Related Documentation

- [AI Client Guide](15-ai-client-guide.md)
- [Error Tracking with Sentry](19-error-tracking-sentry.md)
