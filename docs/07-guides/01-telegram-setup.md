# Telegram Bot Setup

Complete guide to setting up Telegram notifications for Lugar.

## Overview

You'll need to:

1. Create a Telegram bot (5 minutes)
2. Create a private group with your wife
3. Add the bot to the group
4. Get the chat ID
5. Configure Lugar

## Step 1: Create Your Bot

### 1.1: Message @BotFather

1. Open Telegram (phone or desktop)
2. Search for **@BotFather**
3. Send: `/newbot`

### 1.2: Name Your Bot

```
BotFather: Alright, a new bot. How are we going to call it?
           Please choose a name for your bot.

You: Barcelona Apartment Finder
```

### 1.3: Choose Username

Must end in "bot":

```
BotFather: Good. Now let's choose a username for your bot.
           It must end in `bot`. Like this, for example: TetrisBot or tetris_bot.

You: BarcelonaApartmentBot
```

### 1.4: Save Your Bot Token

```
BotFather: Done! Congratulations on your new bot.
           Here is your token:

           123456789:ABCdefGHIjklMNOpqrsTUVwxyz1234567

           Keep your token secure and store it safely.
```

**IMPORTANT:** Copy and save this token! You'll need it later.

```bash
# Save to .env file (do this later)
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz1234567
```

## Step 2: Create Private Group

### 2.1: Create Group

1. In Telegram, tap **New Group**
2. Add your wife to the group
3. Name it: "Apartment Hunt 2025" (or whatever you like)
4. Create the group

### 2.2: Add Bot to Group

1. Open the group
2. Tap group name at top → **Add Members**
3. Search for your bot: `@BarcelonaApartmentBot`
4. Add it to the group

Your group should now have 3 members:

- You
- Your wife
- BarcelonaApartmentBot

## Step 3: Get Chat ID

You need the group's chat ID to tell Lugar where to send messages.

### Method 1: Using @RawDataBot (Easiest)

1. Add **@RawDataBot** to your group
2. It will send a message showing group info
3. Look for `"id": -1001234567890`
4. Copy that number (including the minus sign!)
5. Remove @RawDataBot from the group

```json
{
  "message": {
    "chat": {
      "id": -1001234567890,  ← THIS IS YOUR CHAT ID
      "title": "Apartment Hunt 2025",
      "type": "supergroup"
    }
  }
}
```

### Method 2: Using Your Bot

If you already have Lugar running:

1. In the group, send any message (e.g., "Hello")
2. Check Lugar logs for the chat ID:

   ```bash
   docker-compose logs app | grep "chat_id"
   ```

### Method 3: Using Telegram API

```bash
# Replace YOUR_BOT_TOKEN with your actual token
curl "https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates"

# Look for "chat":{"id": -1001234567890 in the response
```

## Step 4: Configure Lugar

### 4.1: Edit .env File

```bash
# Copy example
cp .env.example .env

# Edit with your values
nano .env
```

Add your tokens:

```bash
# Telegram Configuration
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz1234567
TELEGRAM_CHAT_ID=-1001234567890
```

### 4.2: Restart Lugar

```bash
# If using Docker
docker-compose restart app

# Check logs to confirm it started
docker-compose logs -f app
```

## Step 5: Test Your Setup

### 5.1: Send /start Command

In your Telegram group, send:

```
/start
```

The bot should respond with a welcome message:

```
👋 Welcome to Lugar!

I'll help you find the perfect apartment in Barcelona.

Currently monitoring:
✅ Idealista
✅ Fotocasa
...
```

### 5.2: Check System Status

Send:

```
/status
```

Expected response:

```
✅ System Running

🕐 Last scrape: 3 minutes ago
📊 Found 42 listings
🎯 8 matched criteria
...
```

### 5.3: Wait for First Notification

Notifications will arrive when:

1. Next scrape finds a new listing (happens every 30 minutes)
2. The listing scores above threshold (default: 70/100)

To test immediately, temporarily lower threshold:

```json
// config/preferences.json
{
  "notification_threshold": 0  // Notify for everything (temporary!)
}
```

Then restart and wait for next scrape.

## Troubleshooting

### Bot not responding to /start

**Check:**

1. Is bot added to group? (Check group members)
2. Is `TELEGRAM_BOT_TOKEN` correct in `.env`?
3. Is Lugar app running? (`docker-compose ps`)
4. Check logs: `docker-compose logs app`

**Fix:**

```bash
# Restart app
docker-compose restart app

# Try /start again
```

### Bot responds but no notifications

**Check:**

1. Is `TELEGRAM_CHAT_ID` correct (with minus sign)?
2. Are any listings being scraped? (Check `/status`)
3. Is notification threshold too high?
4. Are quiet hours enabled?

**Fix:**

```bash
# Temporarily lower threshold
echo '{"notification_threshold": 0}' > config/preferences.json

# Restart
docker-compose restart app

# Wait for next scrape (max 30 min)
```

### Wrong chat receiving messages

**Problem:** Messages going to your personal chat instead of group

**Fix:** Make sure `TELEGRAM_CHAT_ID` is the GROUP ID (starts with -100), not your personal ID.

```bash
# Group ID (correct)
TELEGRAM_CHAT_ID=-1001234567890

# Personal ID (wrong for group notifications)
TELEGRAM_CHAT_ID=123456789
```

### Multiple bots responding

**Problem:** You have multiple instances of Lugar running

**Fix:**

```bash
# Stop all instances
docker-compose down

# Start just one
docker-compose up -d

# Verify only one running
docker ps | grep lugar
```

## Advanced Configuration

### Quiet Hours

Don't receive notifications at night:

```json
// config/preferences.json
{
  "quiet_hours": {
    "enabled": true,
    "start": "22:00",  // 10 PM
    "end": "08:00"     // 8 AM
  }
}
```

### Multiple Chat IDs

Send to both group and personal chat:

```bash
# .env
TELEGRAM_CHAT_ID=-1001234567890,123456789
# Group ID, then your personal ID
```

### Custom Bot Commands

Add custom commands by modifying `src/telegram/commands.py`:

```python
async def handle_custom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /custom command"""
    await update.message.reply_text("Custom response!")

# Register in bot.py
application.add_handler(CommandHandler("custom", handle_custom))
```

## Bot Privacy Settings

### Recommended Settings

Message @BotFather:

```
You: /mybots
BotFather: Choose a bot

You: @BarcelonaApartmentBot
BotFather: What do you want to do?

You: Bot Settings → Group Privacy → Turn OFF

# This allows bot to see all messages in group (optional)
```

### Useful Bot Settings

```
/setdescription - Set bot description
/setabouttext - Set "About" text
/setuserpic - Set bot profile picture
/deletebot - Delete bot (careful!)
```

## Security

### Keep Token Secret

**Never:**

- Commit token to git
- Share token publicly
- Post token in screenshots

**Always:**

- Store in `.env` (gitignored)
- Use environment variables
- Rotate token if exposed

### Revoke Compromised Token

If your token is exposed:

1. Message @BotFather
2. Send: `/mybots`
3. Choose your bot
4. **API Token** → **Revoke current token**
5. Get new token
6. Update `.env` with new token

### Verify It's Your Bot

Before trusting a bot:

1. Check it was created by @BotFather
2. Verify bot username matches what you created
3. Only add to private group, not public groups

## Next Steps

Now that Telegram is set up:

1. **[Customize Search Criteria](./03-customizing-ai-filters.md)** - Set your apartment preferences
2. **[Using the Bot](../03-features/03-telegram-bot.md)** - Learn all commands
3. **[Deployment](../05-deployment/README.md)** - Deploy to production

## Reference

- **Telegram Bot API Docs:** <https://core.telegram.org/bots/api>
- **@BotFather:** <https://t.me/botfather>
- **python-telegram-bot Docs:** <https://docs.python-telegram-bot.org/>
