# Local Development Setup

Complete guide for setting up a Lugar development environment.

## Prerequisites

Ensure you have installed:

- Python 3.11+
- PostgreSQL 14+
- Git
- (Optional) Docker & Docker Compose

## Quick Setup

```bash
# Clone repository
git clone https://github.com/jpoindexter/lugar.git
cd lugar

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials (see Configuration section below)

# Set up database
createdb lugar
alembic upgrade head

# Verify setup
pytest
```

## Configuration

### Environment Variables

Edit `.env`:

```bash
# Minimum required for development
DATABASE_URL=postgresql://postgres:password@localhost:5432/lugar
TELEGRAM_BOT_TOKEN=your_bot_token  # Get from @BotFather
TELEGRAM_CHAT_ID=your_chat_id      # Get from @RawDataBot
ANTHROPIC_API_KEY=your_claude_key  # Optional: use mock for testing

# Development settings
ENVIRONMENT=development
LOG_LEVEL=DEBUG
USE_MOCK_AI=true  # Start with mock to avoid API costs
```

### Search Preferences

Edit `config/preferences.json` with your actual apartment criteria.

### Telegram Bot Setup

See [Telegram Setup Guide](../07-guides/01-telegram-setup.md) for detailed instructions.

**Quick version**:

1. Message @BotFather → `/newbot`
2. Get bot token
3. Create group, add bot
4. Message @RawDataBot in group to get chat ID

## Running Locally

### Option 1: Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Option 2: Manual (Multiple Terminals)

**Terminal 1 - Scraper**:

```bash
source venv/bin/activate
python -m src.scheduler
```

**Terminal 2 - Telegram Bot**:

```bash
source venv/bin/activate
python -m src.telegram.bot
```

**Terminal 3 - API (optional)**:

```bash
source venv/bin/activate
uvicorn src.main:app --reload
```

## Database Management

### Create Database

```bash
# Using psql
createdb lugar

# Or via SQL
psql -U postgres -c "CREATE DATABASE lugar;"
```

### Run Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Show current version
alembic current
```

### Reset Database

```bash
# Drop and recreate
dropdb lugar && createdb lugar
alembic upgrade head
```

## Development Tools

### IPython Shell

```bash
# Interactive Python with all imports
ipython

# Load models
from src.database import Listing, Session
session = Session()

# Query listings
listings = session.query(Listing).all()
```

### Database GUI

**Option 1: pgAdmin** (included in docker-compose)

```bash
docker-compose --profile dev-tools up -d
# Open http://localhost:5050
# Login: admin@lugar.local / admin
```

**Option 2: psql**

```bash
psql -d lugar

# Useful commands
\dt             # List tables
\d listings     # Describe table
\x              # Toggle expanded display
```

### Code Formatting

```bash
# Format code
black src/ tests/

# Check formatting (don't modify)
black --check src/

# Lint code
flake8 src/ tests/

# Type check
mypy src/
```

## Testing

### Run Tests

Lugar uses a 3-layer testing strategy:

```bash
# 1. Unit tests (fast, ~2s) - Run on every commit
pytest -m unit

# 2. Integration tests (medium, ~5-10s) - Run before push
pytest -m integration

# 3. E2E tests (slow, ~30-60s) - Run before deployment
docker-compose --profile test up --abort-on-container-exit

# Run all tests
pytest

# With coverage
pytest --cov=src --cov-report=html tests/
open htmlcov/index.html
```

### Test with Markers

```bash
# Run only scraper tests
pytest -m scraper

# Skip slow tests
pytest -m "not slow"

# Run specific test file
pytest tests/unit/test_scrapers.py -v
```

### Docker Testing

```bash
# Run integration/E2E tests with real PostgreSQL
docker-compose --profile test up --abort-on-container-exit

# Run specific tests
docker-compose --profile test run test-runner pytest tests/integration/ -v

# Cleanup
docker-compose --profile test down -v
```

See [Testing Guide](./04-testing.md) for comprehensive documentation.

## Debugging

### Enable Debug Logging

Edit `.env`:

```bash
LOG_LEVEL=DEBUG
```

### Debug Scraper

```python
# Add to scraper code
import pdb; pdb.set_trace()

# Or use print debugging
print(f"Found {len(listings)} listings")
```

### Save HTML for Inspection

```python
# In scraper
response = requests.get(url)
with open('debug_output.html', 'w') as f:
    f.write(response.text)
```

### Test Single Listing

```python
from src.ai.filter import analyze_listing
from src.database import Session, Listing

session = Session()
listing = session.query(Listing).first()
result = analyze_listing(listing)
print(result)
```

## Common Issues

### PostgreSQL Not Running

```bash
# macOS
brew services start postgresql@14

# Linux
sudo systemctl start postgresql

# Check status
pg_isready
```

### Port Already in Use

```bash
# Find process using port 5432
lsof -i :5432

# Kill process
kill -9 <PID>
```

### Module Import Errors

```bash
# Ensure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Alembic Migration Conflicts

```bash
# If migrations are out of sync
alembic stamp head  # Mark current as up-to-date

# If migration file conflicts
# Manually edit migration files or delete and regenerate
```

## Development Workflow

### Feature Development

```bash
# 1. Create feature branch
git checkout -b feature/add-habitaclia-scraper

# 2. Make changes
# Edit src/scrapers/habitaclia.py

# 3. Add tests
# Edit tests/test_scrapers.py

# 4. Run tests
pytest

# 5. Format code
black src/ tests/
flake8 src/ tests/

# 6. Commit
git add .
git commit -m "feat: add Habitaclia scraper"

# 7. Push
git push -u origin feature/add-habitaclia-scraper
```

### Database Schema Changes

```bash
# 1. Edit models in src/database.py

# 2. Generate migration
alembic revision --autogenerate -m "add building_year column"

# 3. Review generated migration in migrations/versions/

# 4. Apply migration
alembic upgrade head

# 5. Test with fresh database
dropdb lugar_test && createdb lugar_test
DATABASE_URL=postgresql://localhost/lugar_test alembic upgrade head
```

## Performance

### Profile Code

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# Your code here
run_scrapers()

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # Top 20 slowest functions
```

### Monitor Database Queries

```python
# Enable SQLAlchemy query logging
import logging
logging.basicConfig()
logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
```

## Hot Reload

### Python Files

Most changes to `.py` files will be automatically reloaded when running with `--reload` flag (for API) or by manually restarting the scraper/bot.

### Configuration Files

Changes to `config/*.json` require restart:

```bash
# Stop (Ctrl+C)
# Start again
python -m src.scheduler
```

### Database Schema

Requires migration:

```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
# Restart application
```

## Next Steps

- [Understand Project Structure](./02-project-structure.md)
- [Add Your First Scraper](./03-adding-scrapers.md)
- [Write Tests](./04-testing.md)

---

[← Back: Development](./README.md) | [Next: Project Structure →](./02-project-structure.md)
