# Homebrew Setup Guide (macOS)

**Last Updated**: 2025-10-26
**Platform**: macOS
**Purpose**: Install Lugar dependencies via Homebrew

---

## Prerequisites

- macOS 10.15+
- Homebrew installed (`/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`)

---

## Step 1: Install PostgreSQL 15

```bash
# Install
brew install postgresql@15

# Start service
brew services start postgresql@15

# Verify
psql --version  # Should show: psql (PostgreSQL) 15.x
```

### Create Database

```bash
# Create database
createdb lugar

# Verify
psql lugar -c "SELECT 1;"
# Should output: 1 row
```

---

## Step 2: Install Redis

```bash
# Install
brew install redis

# Start service
brew services start redis

# Verify
redis-cli ping
# Should output: PONG
```

---

## Step 3: Python & Dependencies

```bash
# Install Python 3.11
brew install python@3.11

# Create virtual environment
python3.11 -m venv venv

# Activate
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Step 4: LM Studio (Optional but Recommended)

**Download**: https://lmstudio.ai

**Install**: Drag to Applications

**Load Model**:
1. Open LM Studio
2. Search for "Qwen2.5-14B-Instruct-Q6_K"
3. Download (11GB)
4. Start server (port 1234)

**Verify**:
```bash
curl http://localhost:1234/v1/models
# Should return JSON with model info
```

---

## Step 5: Environment Variables

```bash
# Copy example
cp .env.example .env

# Edit with your values
nano .env
```

**Required variables**:
```bash
DATABASE_URL=postgresql://$(whoami)@localhost:5432/lugar
TELEGRAM_BOT_TOKEN=your_token_from_botfather
TELEGRAM_CHAT_ID=your_chat_id
```

---

## Step 6: Database Migrations

```bash
source venv/bin/activate
alembic upgrade head
```

---

## Step 7: Verify Setup

```bash
python scripts/verify_setup.py
```

**Expected output**:
```
✅ Configuration Files
✅ Dependencies
✅ Environment Variables
✅ Database Connection
✅ Database Tables
✅ Redis Connection

All checks passed!
```

---

## Service Management

### Check Services

```bash
brew services list
```

**Should show**:
```
postgresql@15  started
redis          started
```

### Restart Services

```bash
brew services restart postgresql@15
brew services restart redis
```

### Stop Services

```bash
brew services stop postgresql@15
brew services stop redis
```

---

## Troubleshooting

### PostgreSQL Won't Start

```bash
# Check logs
tail -f /opt/homebrew/var/log/postgresql@15.log

# Reset (last resort)
brew services stop postgresql@15
rm -rf /opt/homebrew/var/postgresql@15
initdb /opt/homebrew/var/postgresql@15
brew services start postgresql@15
```

### Redis Won't Start

```bash
# Check logs
tail -f /opt/homebrew/var/log/redis.log

# Check config
cat /opt/homebrew/etc/redis.conf
```

---

## Related Documentation

- [Quick Start](01-quick-start.md)
- [Installation Guide](02-installation.md)
- [Local Setup](../04-development/01-local-setup.md)
