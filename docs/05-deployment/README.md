# Deployment

Deploy Lugar to production.

## Deployment Options

### 1. Docker (Recommended for MVP)

Run anywhere Docker is supported. Best for:

- Local deployment (your own computer/server)
- Self-hosted VPS
- Simple setup

[Docker Deployment Guide](./01-docker.md)

### 2. Railway.app (Free Tier)

Easy PaaS with generous free tier. Best for:

- Quick deployment
- No infrastructure management
- Built-in PostgreSQL

[Railway Deployment Guide](./02-railway.md)

### 3. Render.com (Free Tier)

Alternative PaaS with free tier. Best for:

- Free PostgreSQL  (limited)
- Auto-deploy from GitHub
- Simple configuration

[Render Deployment Guide](./03-render.md)

## Comparison

| Feature | Docker (Local) | Railway | Render |
|---------|---------------|---------|--------|
| **Cost** | Free (your hardware) | Free tier available | Free tier available |
| **Setup Difficulty** | Medium | Easy | Easy |
| **Maintenance** | Manual updates | Auto-deploy | Auto-deploy |
| **Database** | Self-hosted | Managed Postgres | Managed Postgres |
| **Uptime** | Depends on your setup | 99.9% | 99.9% |
| **Scaling** | Manual | Easy | Easy |
| **Custom Domain** | Yes (if you have one) | Yes | Yes |
| **Best For** | Full control | Quick start | Free tier |

## Prerequisites

All deployment options require:

- [ ] Telegram bot token (from @BotFather)
- [ ] Telegram chat ID (from @RawDataBot)
- [ ] Anthropic API key (or OpenAI)
- [ ] PostgreSQL database (local or cloud)

Optional:

- [ ] Custom domain
- [ ] SSL certificate (usually auto)

## Environment Variables

All deployments need these environment variables:

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/dbname

# Telegram
TELEGRAM_BOT_TOKEN=123456789:ABCdef...
TELEGRAM_CHAT_ID=123456789

# AI
ANTHROPIC_API_KEY=sk-ant-...
# or
OPENAI_API_KEY=sk-...

# Application
LOG_LEVEL=INFO
SCRAPE_INTERVAL_MINUTES=30
```

See: [Environment Variables Guide](./04-environment-variables.md)

## Quick Start (Docker)

```bash
# 1. Clone repository
git clone https://github.com/jpoindexter/lugar.git
cd lugar

# 2. Copy environment file
cp .env.example .env
# Edit .env with your values

# 3. Start with Docker Compose
docker-compose up -d

# 4. Check logs
docker-compose logs -f

# 5. Check status via Telegram
# Send /status to your bot
```

## Quick Start (Railway)

```bash
# 1. Install Railway CLI
npm install -g @railway/cli

# 2. Login
railway login

# 3. Initialize project
railway init

# 4. Add PostgreSQL
railway add postgres

# 5. Set environment variables
railway variables set TELEGRAM_BOT_TOKEN=...
railway variables set TELEGRAM_CHAT_ID=...
# ... (set all required variables)

# 6. Deploy
railway up
```

## Post-Deployment

### Verify Deployment

1. **Check service is running:**

   ```bash
   # Docker
   docker ps

   # Railway
   railway status

   # Render
   # Check dashboard
   ```

2. **Test Telegram bot:**
   Send `/status` command to your bot. Should respond with system status.

3. **Check logs:**

   ```bash
   # Docker
   docker-compose logs -f app

   # Railway
   railway logs

   # Render
   # View logs in dashboard
   ```

4. **Verify scraping:**
   Wait for next scrape cycle (30 min default) or manually trigger.

5. **Test notifications:**
   Temporarily lower notification threshold to ensure you get alerts.

### Database Migrations

Run migrations on first deployment:

```bash
# Docker
docker-compose exec app alembic upgrade head

# Railway
railway run alembic upgrade head

# Render
# Add to build command in dashboard:
# alembic upgrade head && python -m src.main
```

### Monitoring

**Check system health:**

- Send `/status` via Telegram regularly
- Check logs for errors
- Monitor database size
- Watch API usage (AI costs)

**Set up alerts:**

- Discord webhook for errors (optional)
- Email alerts for system down (optional)
- Budget alerts for AI usage

## Scaling

### Vertical Scaling

Increase resources if needed:

- More RAM (larger database caching)
- More CPU (faster scraping)
- More disk (more listing history)

### Horizontal Scaling

Not needed for MVP (monitoring 2-3 sites). In future:

- Separate scraper workers
- Load-balanced API servers
- Redis for caching

## Backup

### Database Backups

**Docker (pg_dump):**

```bash
docker-compose exec postgres pg_dump -U postgres lugar > backup.sql
```

**Railway:**
Automatic backups included in plan.

**Render:**
Manual backups via dashboard.

### Configuration Backups

Backup these files:

- `config/preferences.json`
- `config/scrapers.json`
- `.env` (securely!)

## Troubleshooting

### Service won't start

1. Check environment variables are set correctly
2. Check database connection
3. View logs for error messages
4. Verify all dependencies installed

### Bot not responding

1. Check `TELEGRAM_BOT_TOKEN` is correct
2. Check `TELEGRAM_CHAT_ID` is correct
3. Verify bot has started (check logs)
4. Try restarting service

### No listings being scraped

1. Check scraper configuration
2. Verify internet connection
3. Check for rate limiting
4. View scraper logs for errors

### Database connection errors

1. Check `DATABASE_URL` format
2. Verify database is running
3. Check database credentials
4. Ensure database is accessible from app

## Security

### Secrets Management

- Never commit `.env` to git
- Use environment variables for all secrets
- Rotate API keys periodically
- Use strong database passwords

### Network Security

- Use HTTPS for all external connections
- Restrict database access to app only
- Use firewalls where available
- Keep dependencies updated

## Cost Estimation

**Free Tier (Recommended for MVP):**

- Railway/Render: Free tier sufficient for 2-3 sites
- PostgreSQL: Free tier (10GB usually enough)
- AI (Claude Haiku): ~$5-10/month for active hunting
- **Total:** ~$5-10/month

**Paid (Future):**

- VPS (DigitalOcean/Linode): $5-10/month
- Managed PostgreSQL: $15/month
- AI (more usage): $20-50/month
- **Total:** ~$40-75/month

## Next Steps

- [Docker Deployment](./01-docker.md)
- [Railway Deployment](./02-railway.md)
- [Render Deployment](./03-render.md)
- [Environment Variables](./04-environment-variables.md)

## Additional Deployment Options

### Homebrew Deployment (macOS/Linux)

For deploying without Docker, see [Homebrew Deployment Guide](02-homebrew-deployment.md).

**Key features**:
- PostgreSQL 15 + Redis via Homebrew
- LM Studio for local AI
- systemd/launchd service management
- Perfect for single-server setups

### Environment Variables

Complete reference: [Environment Variables](04-environment-variables.md)

**Critical variables**:
- `AI_PROVIDER=lm_studio` - Use local AI (FREE)
- `AI_FALLBACK_PROVIDER=anthropic` - Cloud fallback
- `DATABASE_URL` - PostgreSQL connection
- `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`
