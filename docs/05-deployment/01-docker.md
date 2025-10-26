# Docker Deployment

Deploy Lugar using Docker and Docker Compose.

## Prerequisites

- Docker 20.10+ installed
- Docker Compose 2.0+ installed
- 2GB RAM available
- 10GB disk space

## Quick Start

```bash
# 1. Clone repository
git clone https://github.com/jpoindexter/lugar.git
cd lugar

# 2. Configure environment
cp .env.example .env
nano .env  # Edit with your values

# 3. Start services
docker-compose up -d

# 4. Check logs
docker-compose logs -f

# 5. Initialize database
docker-compose exec app alembic upgrade head

# 6. Test via Telegram
# Send /status to your bot
```

## Docker Compose Configuration

The `docker-compose.yml` defines 3 services:

### 1. PostgreSQL Database

```yaml
postgres:
  image: postgres:14-alpine
  environment:
    POSTGRES_DB: lugar
    POSTGRES_USER: postgres
    POSTGRES_PASSWORD: ${DB_PASSWORD}
  volumes:
    - postgres_data:/var/lib/postgresql/data
  ports:
    - "5432:5432"
```

### 2. Redis (Optional - for caching)

```yaml
redis:
  image: redis:7-alpine
  ports:
    - "6379:6379"
```

### 3. Application

```yaml
app:
  build: .
  depends_on:
    - postgres
    - redis
  environment:
    - DATABASE_URL=postgresql://postgres:${DB_PASSWORD}@postgres:5432/lugar
    - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
    - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID}
    - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
  volumes:
    - ./config:/app/config
    - ./logs:/app/logs
  restart: unless-stopped
```

## Configuration

### Environment Variables (.env)

```bash
# Database
DB_PASSWORD=your_secure_password_here

# Telegram
TELEGRAM_BOT_TOKEN=123456789:ABCdef...
TELEGRAM_CHAT_ID=123456789

# AI
ANTHROPIC_API_KEY=sk-ant-...

# Optional
LOG_LEVEL=INFO
SCRAPE_INTERVAL_MINUTES=30
```

### Search Criteria (config/preferences.json)

Already configured, edit as needed:

```json
{
  "criteria": {
    "price": {"min": 800, "max": 1400},
    "size": {"min": 50},
    "neighborhoods": ["Eixample", "Gràcia"]
  }
}
```

## Commands

### Start Services

```bash
docker-compose up -d
```

### Stop Services

```bash
docker-compose down
```

### View Logs

```bash
# All services
docker-compose logs -f

# Just app
docker-compose logs -f app

# Last 100 lines
docker-compose logs --tail=100 app
```

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart just app
docker-compose restart app
```

### Update Code

```bash
# Pull latest code
git pull origin main

# Rebuild and restart
docker-compose up -d --build
```

### Database Operations

```bash
# Access PostgreSQL CLI
docker-compose exec postgres psql -U postgres -d lugar

# Run migrations
docker-compose exec app alembic upgrade head

# Create new migration
docker-compose exec app alembic revision --autogenerate -m "description"

# Backup database
docker-compose exec postgres pg_dump -U postgres lugar > backup.sql

# Restore database
cat backup.sql | docker-compose exec -T postgres psql -U postgres lugar
```

### Application Shell

```bash
# Python REPL with app context
docker-compose exec app python

# Run specific script
docker-compose exec app python -m src.scripts.manual_scrape

# Shell access
docker-compose exec app /bin/bash
```

## Monitoring

### Health Check

```bash
# Check if services are running
docker-compose ps

# Expected output:
# NAME                COMMAND              SERVICE    STATUS
# lugar-postgres-1    "docker-entrypoint…" postgres   Up
# lugar-redis-1       "docker-entrypoint…" redis      Up
# lugar-app-1         "python -m src.mai…" app        Up
```

### Resource Usage

```bash
# Container stats
docker stats

# Disk usage
docker system df

# Clean up unused images/volumes
docker system prune -a
```

### Logs

Logs are persisted in `./logs/` directory:

```bash
# View logs on host
tail -f logs/lugar.log
tail -f logs/scrapers.log
tail -f logs/telegram.log
```

## Production Deployment

### Use Docker Secrets (More Secure)

Instead of `.env` file, use Docker secrets:

```yaml
# docker-compose.prod.yml
services:
  app:
    environment:
      - DATABASE_URL_FILE=/run/secrets/database_url
      - TELEGRAM_BOT_TOKEN_FILE=/run/secrets/telegram_bot_token
    secrets:
      - database_url
      - telegram_bot_token

secrets:
  database_url:
    external: true
  telegram_bot_token:
    external: true
```

Create secrets:

```bash
echo "postgresql://..." | docker secret create database_url -
echo "123456789:ABC..." | docker secret create telegram_bot_token -
```

### Enable Auto-Restart

Ensure service restarts on failure:

```yaml
app:
  restart: unless-stopped  # or 'always'
```

### Set Resource Limits

Prevent memory/CPU overuse:

```yaml
app:
  deploy:
    resources:
      limits:
        cpus: '1.0'
        memory: 1G
      reservations:
        memory: 512M
```

### Logging Configuration

Use JSON logging for production:

```yaml
app:
  logging:
    driver: "json-file"
    options:
      max-size: "10m"
      max-file: "3"
```

## Backup & Restore

### Automated Backups

Add to crontab on host:

```bash
# Daily database backup at 2 AM
0 2 * * * cd /path/to/lugar && docker-compose exec -T postgres pg_dump -U postgres lugar | gzip > backups/lugar_$(date +\%Y\%m\%d).sql.gz
```

### Restore from Backup

```bash
gunzip < backups/lugar_20250101.sql.gz | docker-compose exec -T postgres psql -U postgres lugar
```

## Troubleshooting

### Can't connect to PostgreSQL

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
docker-compose logs postgres

# Test connection from app
docker-compose exec app python -c "from src.database import engine; print(engine.connect())"
```

### App keeps restarting

```bash
# Check logs for error
docker-compose logs --tail=50 app

# Common issues:
# - Invalid environment variables
# - Can't connect to database
# - Missing dependencies
```

### Out of disk space

```bash
# Check disk usage
docker system df

# Remove unused containers/images
docker system prune -a

# Remove old logs
rm logs/*.log.1 logs/*.log.2

# Vacuum database
docker-compose exec postgres vacuumdb -U postgres -d lugar -f
```

### Slow scraping

```bash
# Check if rate limiting is too aggressive
# Edit config/scrapers.json:
{
  "config": {
    "rate_limit_seconds": 1  // Reduce from 3 to 1
  }
}

# Restart app
docker-compose restart app
```

## Advanced

### Multi-Stage Build (Smaller Images)

The `Dockerfile` uses multi-stage builds:

```dockerfile
# Builder stage - compile dependencies
FROM python:3.11-slim as builder
...

# Runtime stage - smaller final image
FROM python:3.11-slim as runtime
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
...
```

### Docker Networks

Services communicate via Docker network:

```bash
# List networks
docker network ls

# Inspect network
docker network inspect lugar_default
```

### Volume Management

```bash
# List volumes
docker volume ls

# Inspect volume
docker volume inspect lugar_postgres_data

# Backup volume
docker run --rm -v lugar_postgres_data:/data -v $(pwd):/backup ubuntu tar czf /backup/postgres_data.tar.gz /data

# Restore volume
docker run --rm -v lugar_postgres_data:/data -v $(pwd):/backup ubuntu tar xzf /backup/postgres_data.tar.gz
```

## Next Steps

- [Railway Deployment](./02-railway.md) - Cloud alternative
- [Environment Variables](./04-environment-variables.md) - Full reference
- [Monitoring](../02-architecture/01-system-overview.md#monitoring) - Advanced monitoring
