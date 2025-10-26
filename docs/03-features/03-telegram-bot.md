# Telegram Bot

How to use Lugar's Telegram bot for apartment notifications.

## Overview

The Telegram bot is your primary interface to Lugar. It sends instant notifications when new matching listings are found and allows you to control the system via commands.

## Setup

See: [Telegram Setup Guide](../07-guides/01-telegram-setup.md) for detailed instructions.

**Quick version:**

1. Create bot with @BotFather
2. Create private group with you + your wife
3. Add bot to group
4. Get group chat ID
5. Add to `.env` file

## Notifications

### New Listing Alert

When a listing scores above your threshold (default: 70), you receive:

```
🏠 **New Match Found!** (Score: 85/100)

📍 **Eixample, Carrer de Aragó 234**
   3rd floor with elevator

💰 **€1,150/month**
   €16.91/m² (8% below area avg)

📐 **68m² | 🛏️ 2 bed | 🚿 1 bath**

✨ **Features:**
   • Balcón (8m²)
   • Aire acondicionado
   • Amueblado
   • Ascensor

🤖 **AI Analysis:**
Excellent value for Eixample! Has your required
balcony and A/C. Quiet street, 3min to metro.
Only 2 days on market - act fast!

🔗 [View on Idealista]
⏰ Posted 23 minutes ago
```

### Photo Attachments

If listing has photos, first photo is included:

```
[📸 Apartment photo]

🏠 New Match Found! (Score: 92/100)
...
```

### Price Changes

If a listing you've been notified about changes price:

```
📉 **Price Drop Alert!**

Previously: €1,200/month
Now: €1,100/month (-8%)

🏠 Carrer de Aragó 234, Eixample
   (Listing from 3 days ago)

🔗 [View updated listing]
```

## Commands

### `/start`

Initialize the bot and see welcome message.

```
You: /start

Bot: 👋 Welcome to Lugar!

I'll help you find the perfect apartment in Barcelona.

Currently monitoring:
✅ Idealista
✅ Fotocasa

Your search criteria:
💰 €800-1,400/month
📐 50m² minimum
🏘️ Eixample, Gràcia, Sants

Commands:
/status - Check system status
/pause - Pause notifications
/resume - Resume notifications
/criteria - View search criteria
/stats - Today's statistics
/help - Show all commands
```

### `/status`

Check if system is running and last scrape time.

```
You: /status

Bot: ✅ **System Running**

🕐 Last scrape: 3 minutes ago
📊 Found 42 listings
🎯 8 matched criteria
🔔 Sent 3 notifications

Next scrape: in 27 minutes
```

### `/pause [duration]`

Temporarily pause notifications.

```
You: /pause 2h

Bot: ⏸️ Notifications paused for 2 hours

Scraping will continue in background.
You won't receive alerts until 8:30 PM.

Use /resume to unpause early.
```

```
You: /pause

Bot: ⏸️ Notifications paused indefinitely

Use /resume when you're ready.
```

### `/resume`

Resume notifications after pausing.

```
You: /resume

Bot: ▶️ Notifications resumed!

You'll now receive alerts for new matches.
```

### `/criteria`

View your current search criteria.

```
You: /criteria

Bot: 🔍 **Your Search Criteria**

💰 Price: €800 - 1,400/month
📐 Size: 50m² minimum
🛏️ Bedrooms: 1-2
🏘️ Neighborhoods:
   • Eixample
   • Gràcia
   • Sants

✅ Required features:
   • Elevator

💚 Preferred features:
   • Balcony or terrace
   • Air conditioning

🎯 AI filters:
   • "Must have balcony or terrace"
   • "Prefer quiet streets"
   • "Close to metro stations"

Notification threshold: 70/100
```

### `/stats`

See today's statistics.

```
You: /stats

Bot: 📊 **Today's Statistics**

🕐 Scrapes run: 18
📋 Total listings found: 234
🆕 New listings: 12
🎯 Matched criteria: 5
🔔 Notifications sent: 2

Top sources:
1. Idealista: 156 listings
2. Fotocasa: 78 listings

Average match score: 62/100
Best match: 92/100 (Carrer Aragó)
```

### `/recent [count]`

Show recent listings (matched or all).

```
You: /recent 5

Bot: 📋 **Last 5 Matches**

1. 🏠 €1,150 | 68m² | Eixample (Score: 85)
   23 min ago | [View]

2. 🏠 €1,200 | 72m² | Gràcia (Score: 82)
   1 hour ago | [View]

...
```

### `/search [query]`

Search listings with natural language.

```
You: /search balcony under 1200

Bot: 🔍 Found 4 listings with balcony under €1,200:

1. €1,150 | 68m² | Eixample
   Balcón 8m², 3rd floor
   [View]

2. €1,100 | 62m² | Poble Sec
   Terracita 5m², 4th floor
   [View]

...
```

### `/ask [question]`

Ask AI questions about listings.

```
You: /ask which listings are closest to metro?

Bot: 🤖 Here are the closest to metro:

1. Carrer Aragó - 2min walk to Passeig de Gràcia (L2, L3, L4)
2. Carrer Consell de Cent - 3min to Urgell (L1)
3. Carrer Mallorca - 4min to Verdaguer (L4, L5)

Would you like details on any of these?
```

### `/favorite [listing_id]`

Mark a listing as favorite.

```
You: /favorite idealista_12345

Bot: ⭐ Added to favorites!

🏠 €1,150 | 68m² | Eixample

View all favorites: /favorites
```

### `/favorites`

List all favorited listings.

```
You: /favorites

Bot: ⭐ **Your Favorites** (3)

1. €1,150 | 68m² | Eixample
   Added 2 days ago | [View]

2. €1,200 | 72m² | Gràcia
   Added 1 week ago | [View]

3. €980 | 55m² | Poble Sec
   Added 1 week ago | [View]
```

### `/help`

Show all available commands.

## Group Chat Features

### Everyone Gets Notified

When bot sends to group, both you and your wife receive notification.

### Discuss Listings

```
Bot: 🏠 New Match Found! €1,150 | Eixample...

You: Looks good! Can you check if it's near metro?

Wife: I'll call them tomorrow morning.

You: Actually skip it, ground floor = noise.

Bot: [You can /hide idealista_12345 to stop seeing it]
```

### Reply to Bot

```
You: @lugar_bot what's wrong with the €800 listing?

Bot: 🤖 Several red flags for €800 listing:
     • 30% below market rate
     • Only 1 photo
     • Vague description
     • Ground floor on busy street

     I'd skip unless you can verify legitimacy.
```

## Notification Settings

### Adjust Threshold

Edit `config/preferences.json`:

```json
{
  "notification_threshold": 80,  // Only scores 80+ notify (default: 70)
  "quiet_hours": {
    "enabled": true,
    "start": "22:00",  // 10 PM
    "end": "08:00"     // 8 AM
  }
}
```

### Notification Frequency

```json
{
  "notifications": {
    "batch_if_multiple": true,  // Group multiple matches
    "max_per_hour": 5,          // Limit to 5 notifications/hour
    "digest_mode": false        // If true, send daily digest instead
  }
}
```

## Advanced Features

### Inline Keyboards

Some notifications include buttons:

```
🏠 New Match Found! ...

[❤️ Favorite] [👎 Hide] [📊 Full Analysis]
```

Tap buttons to interact without typing commands.

### Webhooks

Set up webhooks to trigger external actions:

```json
{
  "webhooks": {
    "on_new_match": "https://yourserver.com/webhook",
    "on_price_drop": "https://yourserver.com/webhook"
  }
}
```

Payload example:

```json
{
  "event": "new_match",
  "listing": {
    "id": "idealista_12345",
    "price": 1150,
    "url": "https://..."
  },
  "score": 85
}
```

## Troubleshooting

### Bot not responding

1. Check bot is added to group
2. Verify `TELEGRAM_BOT_TOKEN` in `.env`
3. Check logs: `tail -f logs/telegram.log`
4. Restart bot: `docker restart lugar-telegram`

### Not receiving notifications

1. Check `/status` - is system running?
2. Check notification threshold (maybe too high)
3. Check quiet hours settings
4. Verify chat ID is correct

### Duplicate notifications

1. Check if bot is in multiple chats
2. Verify deduplication is working
3. Check database for duplicate listings

## Privacy & Security

- Bot only sends to authorized chat IDs (yours)
- No one else can use your bot
- Listing data stays private
- Can revoke bot token anytime via @BotFather

## Next Steps

- [Telegram Setup Guide](../07-guides/01-telegram-setup.md)
- [AI Agents](./02-ai-agents.md)
- [Scrapers](./01-scrapers.md)
