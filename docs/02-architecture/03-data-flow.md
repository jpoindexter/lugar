# Data Flow

How data moves through the Lugar system from listing sites to your Telegram notifications.

## Overview

Data flows through Lugar in several key pipelines:

1. **Scraping Pipeline**: Listing sites → Database
2. **AI Analysis Pipeline**: New listings → AI Filter → Scored listings
3. **Notification Pipeline**: High-score listings → Telegram
4. **User Interaction**: Telegram commands → Database updates

---

## 1. Scraping Pipeline

### Flow Diagram

```
┌─────────────┐
│   Listing   │
│    Sites    │
│ (Idealista) │
│ (Fotocasa)  │
└──────┬──────┘
       │ HTTP Request
       ▼
┌─────────────┐
│   Scraper   │
│   Worker    │
└──────┬──────┘
       │ Parse HTML
       ▼
┌─────────────┐
│  Extract    │
│    Data     │
└──────┬──────┘
       │ Validate
       ▼
┌─────────────┐
│ Dedupe by   │
│     URL     │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ PostgreSQL  │
│  (Listings) │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Emit Event: │
│"new_listing"│
└─────────────┘
```

### Detailed Steps

**Step 1: Scheduler Triggers Scrape**

```python
# Every 15 minutes
scheduler.add_job(
    run_scrapers,
    'interval',
    minutes=15
)
```

**Step 2: Scraper Fetches HTML**

```python
response = requests.get(
    url,
    headers={'User-Agent': random_user_agent()},
    timeout=30
)
html = response.text
```

**Step 3: Parse Listings**

```python
soup = BeautifulSoup(html, 'lxml')
listings = soup.select('article.item')

for listing in listings:
    data = {
        'title': listing.select_one('.title').text,
        'price': extract_price(listing),
        'url': listing.select_one('a')['href'],
        # ... more fields
    }
```

**Step 4: Validate and Clean**

```python
# Remove incomplete listings
if not data.get('price') or not data.get('url'):
    continue

# Normalize price (€1,200 → 1200)
data['price'] = int(data['price'].replace(',', ''))

# Clean neighborhood name
data['neighborhood'] = normalize_neighborhood(data['neighborhood'])
```

**Step 5: Deduplicate**

```python
# Check if listing already exists
existing = db.query(Listing).filter_by(url=data['url']).first()

if existing:
    # Update last_seen_at
    existing.last_seen_at = datetime.utcnow()
    continue  # Don't process as new

# Create new listing
listing = Listing(**data)
db.add(listing)
```

**Step 6: Emit Event**

```python
# Publish event for new listing
events.publish('new_listing', listing_id=listing.id)
```

### Error Handling

**Network Errors**:

```python
try:
    response = requests.get(url, timeout=30)
except requests.Timeout:
    log.warning("Timeout scraping", url=url)
    # Retry with exponential backoff
except requests.ConnectionError:
    log.error("Connection failed", url=url)
    # Skip this run, try again in 15 minutes
```

**Parsing Errors**:

```python
try:
    price = extract_price(listing)
except (AttributeError, ValueError) as e:
    log.warning("Failed to parse listing", error=str(e))
    # Save to error log for manual review
    # Continue with next listing
```

**Rate Limiting**:

```python
if response.status_code == 429:
    # Wait and retry
    time.sleep(60)
    # Reduce frequency for this source
```

---

## 2. AI Analysis Pipeline

### Flow Diagram

```
┌─────────────┐
│   New       │
│  Listing    │
│   Event     │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Hard     │
│   Filters   │
│(Price, Size)│
└──────┬──────┘
       │ Pass
       ▼
┌─────────────┐
│    Load     │
│Preferences  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Build     │
│  AI Prompt  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Claude    │
│  API Call   │
└──────┬──────┘
       │ JSON Response
       ▼
┌─────────────┐
│   Parse     │
│   Score     │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Save to   │
│  Database   │
└──────┬──────┘
       │ If score >= 70
       ▼
┌─────────────┐
│Emit "notify"│
│    Event    │
└─────────────┘
```

### Detailed Steps

**Step 1: Listen for New Listings**

```python
@events.on('new_listing')
def analyze_listing(listing_id):
    listing = db.query(Listing).get(listing_id)
    # Continue to hard filters...
```

**Step 2: Apply Hard Filters**

```python
preferences = load_preferences()

# Check price range
if not (preferences.price.min <= listing.price <= preferences.price.max):
    listing.ai_score = 0
    listing.ai_reasoning = "Price out of range"
    return  # Don't waste AI API call

# Check size
if not (preferences.size.min <= listing.size <= preferences.size.max):
    listing.ai_score = 0
    listing.ai_reasoning = "Size out of range"
    return

# Check deal breakers
if 'ground_floor' in listing.features and 'ground_floor' in preferences.deal_breakers:
    listing.ai_score = 0
    listing.ai_reasoning = "Deal breaker: ground floor"
    return
```

**Step 3: Build AI Prompt**

```python
prompt = f"""
You are an apartment hunting assistant for Barcelona.

User Preferences:
- Location: {preferences.ai_preferences.location}
- Building: {preferences.ai_preferences.building}
- Neighborhood: {preferences.ai_preferences.neighborhood}
- Deal Breakers: {preferences.ai_preferences.deal_breakers}

Listing to Analyze:
- Title: {listing.title}
- Price: €{listing.price}/month (budget: €{preferences.price.min}-{preferences.price.max})
- Size: {listing.size}m² (desired: {preferences.size.min}-{preferences.size.max}m²)
- Location: {listing.neighborhood}, {listing.address}
- Floor: {listing.floor}
- Features: {', '.join(listing.features)}
- Description: {listing.description}

Analyze this listing and respond with JSON:
{{
  "score": 0-100,
  "reasoning": "2-3 sentence explanation",
  "highlights": ["positive 1", "positive 2"],
  "concerns": ["concern 1", "concern 2"]
}}
"""
```

**Step 4: Call Claude API**

```python
response = anthropic.messages.create(
    model="claude-3-haiku-20240307",
    max_tokens=1024,
    temperature=0.3,
    messages=[{"role": "user", "content": prompt}]
)

ai_response = json.loads(response.content[0].text)
```

**Step 5: Save Results**

```python
listing.ai_score = ai_response['score']
listing.ai_reasoning = ai_response['reasoning']
listing.ai_highlights = ai_response['highlights']
listing.ai_concerns = ai_response['concerns']
listing.ai_analyzed_at = datetime.utcnow()

db.commit()
```

**Step 6: Trigger Notification**

```python
if listing.ai_score >= preferences.notification_preferences.min_score_to_notify:
    events.publish('notify_listing', listing_id=listing.id)
```

### Caching Strategy

To save AI API costs:

```python
# Cache AI responses for similar listings
cache_key = f"ai_analysis:{listing.title}:{listing.price}:{listing.neighborhood}"

cached_result = redis.get(cache_key)
if cached_result:
    return json.loads(cached_result)

# Call API
result = call_claude_api(listing)

# Cache for 24 hours
redis.setex(cache_key, 86400, json.dumps(result))
```

---

## 3. Notification Pipeline

### Flow Diagram

```
┌─────────────┐
│  "notify"   │
│    Event    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│Check Paused │
│   Status    │
└──────┬──────┘
       │ Not paused
       ▼
┌─────────────┐
│Check Quiet  │
│    Hours    │
└──────┬──────┘
       │ OK to send
       ▼
┌─────────────┐
│   Format    │
│   Message   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Download   │
│    Photo    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Send to   │
│  Telegram   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ Mark as     │
│  Notified   │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│Log Success  │
└─────────────┘
```

### Detailed Steps

**Step 1: Check Notification Status**

```python
@events.on('notify_listing')
def send_notification(listing_id):
    # Check if notifications are paused
    if get_notification_status() == 'paused':
        log.info("Notifications paused, queuing", listing_id=listing_id)
        queue_for_later(listing_id)
        return

    # Check quiet hours
    now = datetime.now(tz='Europe/Madrid')
    if is_quiet_hours(now):
        log.info("Quiet hours, queuing", listing_id=listing_id)
        queue_for_later(listing_id)
        return
```

**Step 2: Format Message**

```python
listing = db.query(Listing).get(listing_id)

message = f"""
🏠 **New Apartment Found!** ⭐ Score: {listing.ai_score}/100

📍 **{listing.neighborhood}, {listing.address}**
💰 €{listing.price}/month
📐 {listing.size}m² | 🛏️ {listing.bedrooms} bed | 🚿 {listing.bathrooms} bath
🏢 Floor {listing.floor} {'✅ elevator' if listing.has_elevator else '❌ no elevator'}
✨ {', '.join(listing.features[:5])}

🤖 **AI Analysis:**
"{listing.ai_reasoning}"

✅ **Highlights:**
{chr(10).join(f'• {h}' for h in listing.ai_highlights)}

⚠️ **Concerns:**
{chr(10).join(f'• {c}' for c in listing.ai_concerns)}

🔗 [View on {listing.source.title()}]({listing.url})
👀 Posted {time_ago(listing.first_seen_at)}
"""
```

**Step 3: Send to Telegram**

```python
# Send photo with caption
bot.send_photo(
    chat_id=TELEGRAM_CHAT_ID,
    photo=listing.main_photo_url,
    caption=message,
    parse_mode='Markdown',
    reply_markup=create_buttons(listing.id)
)
```

**Step 4: Mark as Notified**

```python
listing.notified_at = datetime.utcnow()
db.commit()

log.info("Notification sent", listing_id=listing.id, score=listing.ai_score)
```

### Error Handling

**Photo Download Fails**:

```python
try:
    photo_url = listing.main_photo_url
except Exception:
    # Send without photo
    bot.send_message(
        chat_id=TELEGRAM_CHAT_ID,
        text=message
    )
```

**Telegram API Error**:

```python
try:
    bot.send_photo(...)
except telegram.error.RetryAfter as e:
    # Rate limited
    time.sleep(e.retry_after)
    bot.send_photo(...)  # Retry
except telegram.error.TelegramError as e:
    log.error("Telegram error", error=str(e))
    # Save to failed notifications table
    # Retry later
```

---

## 4. User Interaction Flow

### Command Processing

```
┌─────────────┐
│    User     │
│   Sends     │
│ /command    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Telegram   │
│   Webhook   │
│(or polling) │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Parse     │
│  Command    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Execute    │
│   Action    │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│Update State │
│ (Database)  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Send      │
│  Response   │
└─────────────┘
```

### Example: /pause Command

```python
@bot.command('pause')
def handle_pause(update, context):
    # Update notification status
    set_notification_status('paused')

    # Send confirmation
    update.message.reply_text(
        "⏸️ Notifications paused.\n"
        "Scraping continues in background.\n"
        "Use /resume to resume notifications."
    )

    log.info("User paused notifications", user_id=update.effective_user.id)
```

### Example: /status Command

```python
@bot.command('status')
def handle_status(update, context):
    # Gather stats
    status = get_notification_status()
    last_scrape = get_last_scrape_time()
    today_count = count_listings_today()

    message = f"""
📊 **Lugar Status**

Status: {'▶️ Active' if status == 'active' else '⏸️ Paused'}
Last Scrape: {time_ago(last_scrape)}
Listings Today: {today_count}
AI Model: Claude Haiku
Monitoring: Idealista, Fotocasa
"""

    update.message.reply_text(message, parse_mode='Markdown')
```

---

## Data Persistence

### What Gets Saved

**Listings Table**:

- All scraped listing data
- AI scores and reasoning
- Notification status
- Timestamps (created, updated, notified)

**Logs** (Optional):

- Scraping activity
- AI API calls and costs
- Notification history
- Errors and warnings

### Data Lifecycle

```
┌──────────┐
│   New    │  Scraper finds listing
│ Listing  │
└────┬─────┘
     │
     ▼
┌──────────┐
│  Active  │  Available for analysis
│          │  ← Last seen < 7 days
└────┬─────┘
     │
     ▼
┌──────────┐
│Archived  │  No longer on site
│          │  ← Last seen > 7 days
└────┬─────┘
     │
     ▼
┌──────────┐
│ Deleted  │  Removed from database
│          │  ← Archived > 30 days
└──────────┘
```

**Cleanup Job**:

```python
@scheduler.scheduled_job('cron', day_of_week='sun', hour=2)
def cleanup_old_listings():
    # Archive listings not seen in 7 days
    old_listings = db.query(Listing).filter(
        Listing.last_seen_at < datetime.now() - timedelta(days=7)
    )
    for listing in old_listings:
        listing.is_active = False

    # Delete archived listings older than 30 days
    very_old = db.query(Listing).filter(
        Listing.is_active == False,
        Listing.last_seen_at < datetime.now() - timedelta(days=30)
    )
    very_old.delete()

    db.commit()
```

---

## Performance Considerations

### Bottlenecks

1. **Scraping**: Network I/O
2. **AI Analysis**: API latency + cost
3. **Database**: Query performance on large datasets

### Optimizations

**Scraping**:

- Async requests (scrape multiple pages in parallel)
- Connection pooling
- Respect rate limits

**AI**:

- Cache similar listings
- Batch process when possible
- Use hard filters first

**Database**:

- Indexes on frequently queried fields
- Limit query results
- Archive old listings

---

## Next Steps

- [Review Database Schema](./04-database-schema.md)
- [Understand Features](../03-features/README.md)
- [Start Development](../04-development/01-local-setup.md)

---

[← Back: Tech Stack](./02-tech-stack.md) | [Up: Architecture](./README.md) | [Next: Database Schema →](./04-database-schema.md)
