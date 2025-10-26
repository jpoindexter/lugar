# AI Agents

How Lugar uses AI to filter and analyze apartment listings.

## Overview

Lugar uses Claude (Anthropic) and optionally GPT-4 to:

1. **Filter** listings based on natural language criteria
2. **Analyze** listings for red flags and insights
3. **Answer** questions about listings via chat

## Filter Agent

Scores each listing (0-100) based on how well it matches your criteria.

### How It Works

**Input:**

- Listing details (price, size, description, features)
- Your search criteria (from `config/preferences.json`)

**Output:**

- Score (0-100)
- Reasoning explaining the score

**Example:**

```python
{
  "listing": {
    "price": 1150,
    "size": 68,
    "bedrooms": 2,
    "neighborhood": "Eixample",
    "description": "Luminoso piso con balcón...",
    "features": ["balcón", "ascensor", "aire acondicionado"]
  },
  "criteria": {
    "price": {"min": 800, "max": 1400},
    "size": {"min": 50},
    "natural_language": [
      "Must have balcony or terrace",
      "Prefer quiet streets",
      "Close to metro"
    ]
  }
}
```

**AI Response:**

```json
{
  "score": 85,
  "reasoning": "Strong match! Price (1150€) is well within budget and good value for 68m² in Eixample. Has required balcony and elevator. Description mentions 'tranquila' suggesting quiet street. Only minor concern: no metro distance mentioned, but Eixample is generally well-connected."
}
```

### Scoring Logic

- **90-100:** Excellent match, notify immediately
- **70-89:** Good match, likely worth viewing
- **50-69:** Decent match, review if limited options
- **0-49:** Poor match, skip unless desperate

### Configuration

Set minimum score threshold for notifications:

```json
// config/preferences.json
{
  "notification_threshold": 70,
  "criteria": {
    // ... your criteria
  }
}
```

## Analyzer Agent

Provides deep insights on individual listings.

### What It Analyzes

**Red Flags:**

- Suspiciously low price for area
- Vague description
- "Contact for price" (hidden costs)
- Ground floor facing busy street
- "Under renovation" (noise, delays)
- Multiple overlapping rental periods

**Price Assessment:**

```
This listing is priced at €16.91/m², which is:
- 8% below average for Eixample (€18.50/m²)
- Fair deal considering 3rd floor no elevator
- Likely negotiable given 45 days on market
```

**Neighborhood Intel:**

```
Eixample, Carrer de Aragó:
- Excellent metro access (3 stations within 5min walk)
- Busy street, expect traffic noise
- Many restaurants, shops nearby
- Generally safe area
- Well-connected to rest of Barcelona
```

**Listing Quality:**

- Number and quality of photos
- Description completeness
- Verified landlord vs agency
- Response rate/time

### Example Analysis

**Input:** Listing for €950, 55m², Gràcia

**Output:**

```
🟢 RECOMMENDED

Price: €950 (€17.27/m²)
✅ Good value - 5% below area average
✅ Competitive for Gràcia neighborhood

Red Flags: None significant
⚠️ Ground floor - check for noise
✅ Many photos (12), all high quality
✅ Detailed description
✅ Agency listing (faster response)

Neighborhood: Gràcia
✅ Quiet, residential area
✅ Plaza del Sol nearby
✅ Fontana metro 4min walk
⚠️ Fewer large supermarkets

Recommendation:
Strong candidate. Schedule viewing ASAP.
Ask about noise levels and window quality.
```

## Chat Agent

Ask questions about listings in natural language.

**Example Questions:**

```
You: "Which listings are closest to a metro?"
Bot: "Here are the 3 closest to metro stations:
      1. Carrer Aragó (2min to Passeig de Gràcia)
      2. Carrer Consell de Cent (3min to Urgell)
      3. ..."

You: "Any with balconies under €1200?"
Bot: "Found 5 listings matching:
     • €1150, 68m², Eixample, balcón 8m²
     • €1100, 62m², Poble Sec, terracita
     • ..."

You: "What's wrong with the €800 listing?"
Bot: "Several red flags for the €800 listing:
     • 30% below market rate (suspicious)
     • Only 1 photo (low quality)
     • Description is vague
     • Ground floor on busy avenue
     I'd skip this one unless you can verify it's legitimate."
```

## AI Cost Optimization

### Model Selection

```python
# Use cheaper models for simple tasks
if task == "basic_filtering":
    model = "claude-3-haiku"  # Fast, cheap
elif task == "deep_analysis":
    model = "claude-3-sonnet"  # Balanced
elif task == "complex_reasoning":
    model = "claude-3-opus"  # Most capable
```

### Prompt Engineering

Efficient prompts = lower costs:

```python
# Good - concise, structured
prompt = f"""Score this listing (0-100):
Price: {price}€, Size: {size}m², Location: {neighborhood}
Criteria: {criteria}
Output JSON: {{"score": int, "reasoning": str}}"""

# Bad - verbose, wastes tokens
prompt = f"""Hello! I need your help analyzing an apartment listing.
The listing I'm looking at is located in {neighborhood} and has a price
of {price} euros per month. The size is {size} square meters...
[etc, very long]
"""
```

### Caching

Cache AI responses for identical inputs:

```python
from functools import lru_cache
import hashlib

def cache_key(listing: Listing, criteria: dict) -> str:
    data = f"{listing.id}:{hash(str(criteria))}"
    return hashlib.md5(data.encode()).hexdigest()

@lru_cache(maxsize=1000)
async def score_with_cache(cache_key: str, listing, criteria):
    return await call_ai_api(listing, criteria)
```

### Free Tier Strategy

**Start Free:**

1. Use Claude Haiku (cheapest)
2. Batch requests (score multiple listings at once)
3. Cache aggressively
4. Only analyze listings above basic threshold

**Estimated Costs (with Claude Haiku):**

- Filter 100 listings: ~$0.05
- Deep analysis 10 listings: ~$0.02
- Chat (20 messages): ~$0.01
- **Monthly (Barcelona apartment hunting): ~$5-10**

## Configuration

```python
# .env
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...  # Optional fallback

# config/preferences.json
{
  "ai": {
    "provider": "anthropic",
    "model": "claude-3-haiku",
    "fallback_provider": "openai",
    "fallback_model": "gpt-3.5-turbo",
    "max_tokens": 500,
    "temperature": 0.3
  }
}
```

## Monitoring AI Usage

```bash
# Check AI costs
python -c "
from src.ai.usage import get_usage_stats
stats = get_usage_stats()
print(f'Total tokens: {stats.total_tokens}')
print(f'Estimated cost: ${stats.estimated_cost:.2f}')
"
```

## Limitations

**AI can get things wrong:**

- Price assessment depends on data quality
- Neighborhood info may be outdated
- Red flags are suggestions, not guarantees
- Always verify important details yourself

**Rate Limits:**

- Claude: 50 requests/min (tier 1)
- OpenAI: 60 requests/min (free tier)

**Privacy:**

- Listing data sent to AI provider
- No personal data included in prompts
- Providers may use data for training (check TOS)

## Future Enhancements

- **Learning:** AI learns your preferences from favorites/rejects
- **Comparison:** "Compare these 3 listings"
- **Negotiation tips:** Suggest offer price
- **Landlord analysis:** Evaluate based on reviews
- **Trend prediction:** "This neighborhood is getting more expensive"

## Next Steps

- [Telegram Bot](./03-telegram-bot.md) - How you interact with Lugar
- [Architecture](../02-architecture/01-system-overview.md) - System design
