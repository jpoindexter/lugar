# AI Cost Tracking Guide

**Last Updated**: 2025-10-26

---

## Cost Overview

### LM Studio (Local)
- **Cost**: $0.00
- **Speed**: ~5 tokens/second
- **Quota**: Unlimited

### Anthropic (Fallback)
- **Model**: Claude Haiku
- **Input**: $0.25 per 1M tokens
- **Output**: $1.25 per 1M tokens
- **Typical listing**: ~$0.0005

---

## Monitoring Costs

### Check Response Metadata

```python
response = client.complete(prompt)

print(f"Provider: {response['provider']}")
print(f"Cost: ${response['cost']:.6f}")
print(f"Tokens: {response['tokens_in']} in, {response['tokens_out']} out")
```

### Prometheus Metrics

```prometheus
# Total cost
lugar_ai_cost_usd_total{provider="anthropic"}

# Total tokens
lugar_ai_tokens_used_total{provider="lm_studio",type="input"}
```

---

## Monthly Projections

**Assumptions**:
- 60 listings/day = 1,800/month
- 90% via LM Studio (free)
- 10% via Anthropic (fallback)

**Cost**:
```
90% × 1,800 × $0.00 = $0.00
10% × 1,800 × $0.0005 = $0.09/month
```

**Total**: ~$0.09/month

---

## Related Documentation

- [AI Client Guide](15-ai-client-guide.md)
- [Prometheus Metrics](20-prometheus-metrics.md)
