# Metrics API Reference

**Last Updated**: 2025-10-26

**Endpoint**: `GET /metrics`

---

## Response Format

Prometheus text format (Content-Type: `text/plain; version=0.0.4`)

---

## Available Metrics

See [Prometheus Metrics Guide](../04-development/20-prometheus-metrics.md) for complete list.

---

## Example Query

```bash
curl http://localhost:8000/metrics | grep lugar_ai_cost
```

**Output**:
```
lugar_ai_cost_usd_total{provider="anthropic"} 0.045
lugar_ai_cost_usd_total{provider="lm_studio"} 0.0
```
