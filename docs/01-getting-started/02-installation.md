# Installation Guide

Manual installation for development or custom deployments.

## Prerequisites

### Required Software

| Software | Minimum Version | Purpose |
|----------|----------------|---------|
| Node.js | 18.x | Web dashboard and tooling |
| Python | 3.11+ | Backend API and scrapers |
| PostgreSQL | 14+ | Database |
| Redis | 7+ | Cache and job queue |
| pnpm | 8.x | Package management |

### Optional

- **Docker** & Docker Compose (for containerized setup)
- **Git** (for version control)

## Installation Methods

### Method 1: Docker Compose (Recommended)

See [Quick Start Guide](./01-quick-start.md)

### Method 2: Manual Installation

Best for development or when you need fine-grained control.

---

## Manual Installation Steps

### 1. Install System Dependencies

#### macOS (Homebrew)

```bash
# Install PostgreSQL
brew install postgresql@14
brew services start postgresql@14

# Install Redis
brew install redis
brew services start redis

# Install Python 3.11
brew install python@3.11

# Install Node.js and pnpm
brew install node@18
npm install -g pnpm
```

#### Ubuntu/Debian

```bash
# PostgreSQL
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql

# Redis
sudo apt install redis-server
sudo systemctl start redis

# Python 3.11
sudo apt install python3.11 python3.11-venv python3-pip

# Node.js 18
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install nodejs
npm install -g pnpm
```

### 2. Clone Repository

```bash
git clone https://github.com/jpoindexter/lugar.git
cd lugar
```

### 3. Set Up Python Backend

```bash
# Navigate to API directory
cd apps/api

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run database migrations
alembic upgrade head
```

### 4. Set Up Web Dashboard

```bash
# Navigate to web directory
cd apps/web

# Install dependencies
pnpm install

# Generate Prisma client
pnpm db:generate
```

### 5. Configure Environment Variables

```bash
# Copy template
cp .env.example .env

# Edit with your values
nano .env  # or use your preferred editor
```

Required variables:

```bash
# Database
DATABASE_URL="postgresql://user:password@localhost:5432/lugar"

# Redis
REDIS_URL="redis://localhost:6379"

# Telegram
TELEGRAM_BOT_TOKEN="your_bot_token"
TELEGRAM_CHAT_ID="your_chat_id"

# AI (optional for testing)
ANTHROPIC_API_KEY="your_key"  # or leave blank
```

See [Configuration Guide](./03-configuration.md) for all options.

### 6. Initialize Database

```bash
# Create database
psql -U postgres -c "CREATE DATABASE lugar;"

# Run migrations
cd apps/api
alembic upgrade head

# Seed initial data (optional)
python scripts/seed.py
```

### 7. Start Services

Open 4 terminal windows:

**Terminal 1 - API Backend:**

```bash
cd apps/api
source venv/bin/activate
uvicorn main:app --reload --port 8000
```

**Terminal 2 - Web Dashboard:**

```bash
cd apps/web
pnpm dev
```

**Terminal 3 - Telegram Bot:**

```bash
cd apps/telegram
source ../api/venv/bin/activate
python bot.py
```

**Terminal 4 - Scraper Worker:**

```bash
cd apps/api
source venv/bin/activate
python -m workers.scraper
```

### 8. Verify Installation

Check each service:

```bash
# API health check
curl http://localhost:8000/health

# Web dashboard
open http://localhost:3000

# Telegram bot
# Send /ping to your bot in Telegram
```

## Development Tools Setup

### VS Code Extensions (Recommended)

```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "bradlc.vscode-tailwindcss",
    "prisma.prisma",
    "dbaeumer.vscode-eslint"
  ]
}
```

### Pre-commit Hooks

```bash
# Install pre-commit
pip install pre-commit

# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

### Testing Setup

All testing dependencies are included in `requirements.txt`:

```bash
# Verify test dependencies installed
pytest --version  # Should show pytest 7.4.4

# Run unit tests (fast, ~2s)
pytest -m unit

# Run integration tests with VCR.py cassettes
pytest -m integration

# Run E2E tests with Docker
docker-compose --profile test up --abort-on-container-exit

# Run all tests with coverage
pytest --cov=src --cov-report=html tests/
open htmlcov/index.html
```

**Testing Tools Installed**:

| Package | Purpose |
|---------|---------|
| pytest-asyncio | Async test support |
| pytest-cov | Coverage reporting |
| vcrpy | HTTP recording/replay |
| pytest-recording | VCR.py integration |
| respx | httpx mocking |
| pytest-docker | Docker fixtures |
| freezegun | Time mocking |
| factory-boy | Test data factories |
| faker | Fake data generation |

See [Testing Guide](../04-development/04-testing.md) for complete documentation.

## Project Structure

After installation, your structure should look like:

```
lugar/
├── apps/
│   ├── api/          # Python FastAPI backend
│   │   ├── venv/     # Python virtual environment
│   │   └── ...
│   ├── web/          # Next.js dashboard
│   │   ├── node_modules/
│   │   └── ...
│   └── telegram/     # Telegram bot
├── packages/
│   ├── db/           # Prisma schema
│   ├── scrapers/     # Scraper modules
│   └── ...
├── config/
├── docs/
└── .env              # Your environment variables
```

## Troubleshooting

### PostgreSQL Connection Failed

**Check PostgreSQL is running:**

```bash
# macOS
brew services list | grep postgresql

# Linux
sudo systemctl status postgresql
```

**Create database manually:**

```bash
psql -U postgres
CREATE DATABASE lugar;
\q
```

**Connection string format:**

```
postgresql://username:password@host:port/database
```

### Redis Connection Failed

**Check Redis is running:**

```bash
redis-cli ping
# Should return: PONG
```

**Start Redis:**

```bash
# macOS
brew services start redis

# Linux
sudo systemctl start redis
```

### Python Package Installation Errors

**Upgrade pip:**

```bash
pip install --upgrade pip setuptools wheel
```

**Install build dependencies:**

```bash
# macOS
brew install python-build-dependencies

# Ubuntu
sudo apt install python3-dev build-essential
```

### pnpm Installation Issues

**Clear cache:**

```bash
pnpm store prune
rm -rf node_modules
pnpm install
```

### Port Already in Use

**Find and kill process:**

```bash
# Find process on port 3000
lsof -i :3000

# Kill process
kill -9 <PID>
```

**Or change port:**

```bash
# Next.js
PORT=3001 pnpm dev

# FastAPI
uvicorn main:app --port 8001
```

## Next Steps

- [Configure Lugar](./03-configuration.md) for your apartment search
- [Set up Telegram Bot](../07-guides/01-telegram-setup.md)
- [Development Workflow](../04-development/01-local-setup.md)

---

[← Back to Getting Started](./README.md) | [Next: Configuration →](./03-configuration.md)
