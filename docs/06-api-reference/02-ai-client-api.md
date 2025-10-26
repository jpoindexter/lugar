# AI Client API Reference

**Last Updated**: 2025-10-26

---

## get_ai_client()

Returns singleton AI client instance.

```python
from src.ai.client import get_ai_client

client = get_ai_client()
```

---

## AIClient.complete()

**Signature**:
```python
def complete(
    prompt: str,
    system_prompt: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None
) -> dict
```

**Parameters**:
- `prompt`: User prompt (required)
- `system_prompt`: System instructions (optional)
- `temperature`: 0.0-2.0, default from settings
- `max_tokens`: Max output tokens, default from settings

**Returns**:
```python
{
    "content": str,        # AI response
    "provider": str,       # "lm_studio" or "anthropic"
    "model": str,          # Model name
    "tokens_in": int,      # Input tokens
    "tokens_out": int,     # Output tokens
    "cost": float,         # USD cost (0.0 for local)
    "duration": float      # Seconds
}
```

**Example**:
```python
response = client.complete(
    prompt="Score this apartment: 2BR, €1200",
    system_prompt="You are a scoring AI. Return 0-100.",
    temperature=0.0,
    max_tokens=10
)

print(response["content"])  # "85"
```

---

## Related Documentation

- [AI Client Guide](../04-development/15-ai-client-guide.md)
- [AI Cost Tracking](../04-development/16-ai-cost-tracking.md)
