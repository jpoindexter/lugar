# AI Client Guide

**Last Updated**: 2025-10-26

---

## Quick Start

```python
from src.ai.client import get_ai_client

client = get_ai_client()

response = client.complete(
    prompt="Score this apartment: 2BR, €1200/month, elevator, balcony",
    system_prompt="You are an apartment filtering AI. Score 0-100."
)

print(response["content"])   # "85"
print(response["provider"])  # "lm_studio"
print(response["cost"])      # 0.0 (local is free!)
```

---

## Configuration

### Primary Provider: LM Studio (Local, FREE)

```bash
# .env
AI_PROVIDER=lm_studio
LM_STUDIO_BASE_URL=http://localhost:1234/v1
LM_STUDIO_MODEL=Qwen2.5-14B-Instruct-Q6_K
```

### Fallback Provider: Anthropic

```bash
AI_FALLBACK_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

---

## Usage

### Basic Completion

```python
client = get_ai_client()

response = client.complete("Hello, how are you?")

# Response structure:
{
    "content": "I'm doing well, thank you!",
    "provider": "lm_studio",
    "model": "Qwen2.5-14B-Instruct-Q6_K",
    "tokens_in": 26,
    "tokens_out": 12,
    "cost": 0.0,
    "duration": 0.58
}
```

### With System Prompt

```python
response = client.complete(
    prompt="What's 2+2?",
    system_prompt="You are a helpful math tutor."
)
```

### Custom Parameters

```python
response = client.complete(
    prompt="Write a poem",
    temperature=0.9,  # More creative
    max_tokens=500
)
```

---

## Automatic Fallback

If LM Studio fails, automatically falls back to Anthropic:

```
1. Try LM Studio (local, free)
   ↓ (fails - server down)
2. Try Anthropic (cloud, paid)
   ↓ (succeeds)
3. Return result
```

**Logs**:
```
[warning] ai_request_failed_trying_fallback provider=lm_studio
[info] ai_request_fallback provider=anthropic
[info] ai_request_fallback_success cost=0.0005
```

---

## Cost Tracking

```python
response = client.complete("Test")

print(f"Cost: ${response['cost']:.6f}")
# LM Studio: $0.000000
# Anthropic: $0.000500
```

---

## Error Handling

```python
try:
    response = client.complete(prompt)
except Exception as e:
    logger.error("ai_failed", error=str(e))
    # Handle error
```

---

## Related Documentation

- [AI Cost Tracking](16-ai-cost-tracking.md)
- [AI Error Handling](17-ai-error-handling.md)
- [AI Client API Reference](../06-api-reference/02-ai-client-api.md)
