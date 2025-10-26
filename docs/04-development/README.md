# Development

Guides for developers working on Lugar.

## Quick Links

- [Local Setup](./01-local-setup.md) - Get your development environment running
- [Project Structure](./02-project-structure.md) - Understand the codebase organization
- [Adding Scrapers](./03-adding-scrapers.md) - Extend to new listing sources
- [Testing](./04-testing.md) - Testing strategy and running tests
- [Code Standards](./05-code-standards.md) - Style guide and best practices
- [Parallel Development](./06-parallel-development.md) - **NEW!** Git worktrees & custom commands for parallel feature development

## Development Workflow

### Initial Setup

```bash
# Clone and set up
git clone https://github.com/jpoindexter/lugar.git
cd lugar
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env with your credentials

# Set up database
createdb lugar
alembic upgrade head

# Run tests
pytest
```

### Daily Development

```bash
# Activate environment
source venv/bin/activate

# Pull latest
git pull

# Run locally
python -m src.scheduler  # Scraper
python -m src.telegram.bot  # Bot
```

### Making Changes

1. Create feature branch: `git checkout -b feature/your-feature`
2. Make changes
3. Add tests
4. Run tests: `pytest -m unit` (fast)
5. Format & lint: `pre-commit run --all-files` (uses Ruff, ~2s)
6. Commit: `git commit -m "feat: your feature"` (pre-commit hooks run automatically)
7. Push and create PR (integration tests run on push)

## Key Concepts

### Architecture Layers

```
Presentation (Telegram Bot)
      ↓
Business Logic (AI Filter, Scrapers)
      ↓
Data Access (SQLAlchemy ORM)
      ↓
Database (PostgreSQL)
```

### Data Flow

```
Scraper → Database → AI Analysis → Notification
```

### Extension Points

- **Scrapers**: Add new listing sources
- **Filters**: Add custom filtering logic
- **Notifications**: Add new notification channels
- **Storage**: Add caching or alternative databases

## Development Principles

### Keep It Simple

- Prefer simple solutions over clever ones
- Write boring, predictable code
- Optimize for readability

### Test Coverage

- Write tests for business logic
- Test scrapers against real HTML (saved snapshots)
- Mock external APIs (Claude, Telegram)

### Performance

- Profile before optimizing
- Cache expensive operations
- Use database indexes

### Security

- Never commit secrets
- Validate all external input
- Sanitize HTML before parsing

## Tools and Libraries

### Core Libraries

- **SQLAlchemy**: Database ORM
- **BeautifulSoup4**: HTML parsing
- **Anthropic**: Claude API client
- **python-telegram-bot**: Telegram integration
- **APScheduler**: Job scheduling

### Development Tools

- **pytest**: Testing framework (with VCR.py, respx, freezegun)
- **ruff**: Modern linter & formatter (10-100x faster than Black/Flake8)
- **mypy**: Type checker
- **pre-commit**: Git hooks (optimized for 2.3s performance)
- **ipython**: Interactive shell
- **Docker Compose**: Test infrastructure (in-memory PostgreSQL)

### IDE Setup

Recommended: **VS Code** or **PyCharm**

VS Code extensions:

- Python
- Pylance
- SQLTools
- Docker

## Common Tasks

### Add a New Scraper

See [Adding Scrapers Guide](./03-adding-scrapers.md)

### Modify Database Schema

```bash
# 1. Edit src/database.py models
# 2. Generate migration
alembic revision --autogenerate -m "description"
# 3. Review migration file
# 4. Apply migration
alembic upgrade head
```

### Debug Scraper

```bash
# Test scraper directly
python -m src.scrapers.idealista

# Save HTML for inspection
# (Add debug code to save response.text)
```

### Test AI Filtering

```bash
# Run AI filter on test listing
python -m src.ai.filter --test
```

## Resources

- [Python Best Practices](https://docs.python-guide.org/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Telegram Bot API](https://core.telegram.org/bots/api)

---

Continue to specific guides:

- [Local Setup →](./01-local-setup.md)
- [Project Structure →](./02-project-structure.md)
- [Adding Scrapers →](./03-adding-scrapers.md)
- [Testing →](./04-testing.md)
- [Code Standards →](./05-code-standards.md)
- [Parallel Development →](./06-parallel-development.md) - **Recommended for team development**

---

[← Back: Architecture](../02-architecture/README.md) | [Next: Local Setup →](./01-local-setup.md)
