# Contributing to Lugar

First off, thank you for considering contributing to Lugar! This is currently a personal project, but contributions are welcome.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Workflow](#development-workflow)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Commit Message Guidelines](#commit-message-guidelines)
- [Testing](#testing)
- [Documentation](#documentation)

## Code of Conduct

This project follows a simple code of conduct:

- Be respectful and constructive
- Welcome newcomers
- Focus on what's best for the project
- Show empathy towards others

## Getting Started

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL (or use Docker)
- Node.js 18+ (for MCP servers)

### Setup Development Environment

1. **Fork and clone the repository**:

   ```bash
   git clone https://github.com/YOUR_USERNAME/lugar.git
   cd lugar
   ```

2. **Install dependencies**:

   ```bash
   make dev-install
   # or manually:
   python3.11 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install -e '.[dev]'
   pre-commit install
   ```

3. **Set up environment variables**:

   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

4. **Start services with Docker**:

   ```bash
   make docker-up
   # or: docker-compose up -d
   ```

5. **Run migrations**:

   ```bash
   make migrate
   # or: alembic upgrade head
   ```

6. **Verify setup**:

   ```bash
   make test
   ```

## Development Workflow

### Using Git Worktrees (Recommended)

Lugar uses Git worktrees for parallel development:

```bash
# Create worktree for new feature
/create-worktree feature-name

# Work in the worktree
cd .trees/feature-name/

# When done, merge back
/merge-feature
```

See `docs/04-development/06-parallel-development.md` for details.

### Using Custom Commands

Lugar includes 21 custom Claude Code commands (`.claude/commands/`):

**Docker**:

- `/dev-up` - Start all services
- `/dev-down` - Stop services
- `/logs [service]` - View logs
- `/rebuild` - Rebuild containers

**Workflow**:

- `/ship` - Complete feature (format→test→commit→push→PR)
- `/quick-commit "message"` - Fast commit & push
- `/test-worktree` - Run all quality checks

**Database**:

- `/migrate "message"` - Create migration

See full list in `docs/04-development/06-parallel-development.md`.

### Making Changes

1. **Create a branch** (or worktree):

   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make changes** following [coding standards](#coding-standards)

3. **Format code**:

   ```bash
   make format
   ```

4. **Run tests**:

   ```bash
   make test
   ```

5. **Run linters**:

   ```bash
   make lint
   make type-check
   ```

6. **Commit** using [conventional commits](#commit-message-guidelines):

   ```bash
   git add .
   git commit -m "feat(scraper): add Fotocasa scraper"
   ```

## Pull Request Process

1. **Update documentation** if needed (README, docs/)
2. **Add tests** for new features
3. **Ensure all tests pass**:

   ```bash
   make ci  # Runs format, lint, type-check, test
   ```

4. **Update CHANGELOG.md** (if significant change)
5. **Create pull request** with clear description:
   - What does this PR do?
   - Why is it needed?
   - How was it tested?
   - Screenshots (if UI changes)

### PR Checklist

- [ ] Code follows style guidelines (Ruff, MyPy)
- [ ] Tests added/updated and passing
- [ ] Documentation updated (docstrings, README, etc.)
- [ ] Commit messages follow conventional commits
- [ ] No merge conflicts
- [ ] CI/CD checks pass
- [ ] All files ≤300 lines
- [ ] Docstring coverage ≥80%
- [ ] No secrets/API keys committed

## Coding Standards

### Python Style (Modern Stack - 2025)

**Primary Tools**:

- **Formatter & Linter**: Ruff (replaces Black, Flake8, isort, pyupgrade, Bandit)
- **Type checker**: MyPy (strict mode)
- **Dead code detection**: Vulture
- **Docstring coverage**: Interrogate
- **Secrets detection**: GitLeaks (pre-commit)

**Run all quality checks**:

```bash
make quality  # Runs lint, type-check, dead-code, docstring-coverage
```

**Individual commands**:

```bash
make format           # Format with Ruff
make lint             # Lint with Ruff
make type-check       # Type check with MyPy
make dead-code        # Find unused code
make docstring-coverage  # Check docstring coverage
make security         # Run security checks
```

### Automated Quality Gates

**Pre-commit hooks** run automatically on `git commit`:

- File size limits (300 lines max)
- Naming conventions (snake_case)
- File organization (correct directories)
- Code formatting (Ruff)
- Import sorting (Ruff)
- Type checking (MyPy)
- Docstring style (pydocstyle)
- Security scanning (GitLeaks, Ruff)
- Dead code detection (Vulture)
- YAML/JSON/Markdown linting

**Performance**: ~10-15 seconds per commit

**To skip hooks** (not recommended):

```bash
git commit --no-verify  # Use sparingly!
```

### Code Principles

1. **Type hints**: All functions must have type hints

   ```python
   def fetch_listings(url: str, max_pages: int = 3) -> List[Listing]:
       pass
   ```

2. **Docstrings**: Public functions need Google-style docstrings

   ```python
   def parse_price(price_str: str) -> int:
       """Extract numeric price from string.

       Args:
           price_str: Price string like "1.200 €/mes"

       Returns:
           Price as integer (1200)

       Raises:
           ValueError: If price cannot be parsed
       """
       pass
   ```

3. **Error handling**: Be explicit

   ```python
   try:
       listing = await scraper.fetch(url)
   except httpx.HTTPError as e:
       logger.error(f"Failed to fetch {url}: {e}")
       raise ScraperError(f"HTTP error: {e}") from e
   ```

4. **Logging**: Use structlog

   ```python
   logger.info("scraper.started", source="idealista", pages=3)
   logger.error("scraper.failed", source="idealista", error=str(e))
   ```

5. **Async**: Use async/await consistently

   ```python
   async def scrape(self) -> List[Listing]:
       async with httpx.AsyncClient() as client:
           response = await client.get(url)
   ```

### File Organization

```
src/
├── scrapers/          # One file per scraper
│   ├── base.py       # BaseScraper interface
│   ├── idealista.py
│   └── fotocasa.py
├── ai/               # AI agents
│   ├── filter.py
│   └── analyzer.py
├── telegram/         # Telegram bot
│   ├── bot.py
│   └── handlers.py
└── database.py       # SQLAlchemy models
```

## Commit Message Guidelines

Use **Conventional Commits** format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation only
- `style`: Code style (formatting, no logic change)
- `refactor`: Code change that neither fixes bug nor adds feature
- `perf`: Performance improvement
- `test`: Adding/updating tests
- `chore`: Maintenance (deps, build, etc)
- `ci`: CI/CD changes

### Examples

```bash
feat(scraper): add Fotocasa scraper

Implements scraper for Fotocasa.es using BeautifulSoup.
Includes price parsing, photo extraction, and deduplication.

Closes #42
```

```bash
fix(ai): handle missing description in filter agent

Filter agent crashed when listing had no description.
Now uses empty string as fallback.

Fixes #58
```

```bash
docs: update installation instructions for macOS

Added Homebrew installation steps for PostgreSQL.
```

## Testing

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_scrapers.py         # Scraper tests
├── test_ai.py              # AI agent tests
├── test_telegram.py        # Telegram bot tests
└── integration/            # Integration tests
    └── test_full_flow.py
```

### Writing Tests

1. **Use pytest fixtures** (see `tests/conftest.py`)

   ```python
   def test_parse_price(sample_listing_data):
       listing = Listing(**sample_listing_data)
       assert listing.price > 0
   ```

2. **Mock external APIs**

   ```python
   @pytest.mark.asyncio
   async def test_scraper_fetch(mock_idealista_html, httpx_mock):
       httpx_mock.add_response(text=mock_idealista_html)
       scraper = IdealistaScraper()
       listings = await scraper.scrape()
       assert len(listings) > 0
   ```

3. **Use markers**

   ```python
   @pytest.mark.unit
   def test_price_parsing():
       pass

   @pytest.mark.integration
   @pytest.mark.slow
   async def test_full_scrape_flow():
       pass
   ```

### Running Tests

```bash
# All tests
make test

# With coverage
make test-cov

# Specific marker
pytest -m unit
pytest -m "not slow"

# Specific file
pytest tests/test_scrapers.py -v

# Specific test
pytest tests/test_scrapers.py::test_price_parsing -v
```

### Test Coverage

- Target: 80%+ coverage
- View report: `make test-cov` → open `htmlcov/index.html`
- CI enforces coverage threshold

## Documentation

### Where to Document

1. **Code**: Docstrings for all public functions/classes
2. **README.md**: Quick start, overview
3. **docs/**: Comprehensive guides
   - `01-getting-started/`: Setup instructions
   - `02-architecture/`: System design
   - `03-features/`: Feature documentation
   - `04-development/`: Development guides
   - `05-deployment/`: Deployment guides
4. **CLAUDE.md**: Instructions for Claude Code

### Documentation Style

- Use Markdown
- Include code examples
- Add screenshots for UI
- Keep it up-to-date (update with code changes)

## Adding a Scraper

See `docs/04-development/03-adding-scrapers.md` for detailed guide.

**Quick steps**:

1. Create `src/scrapers/newsource.py`:

   ```python
   from src.scrapers.base import BaseScraper

   class NewSourceScraper(BaseScraper):
       SOURCE_NAME = "newsource"

       async def scrape(self) -> List[Listing]:
           # Implementation
           pass
   ```

2. Register in `src/scrapers/manager.py`
3. Add tests in `tests/test_scrapers.py`
4. Update `config/scrapers.json`

## Questions?

- **Issues**: Open a GitHub issue
- **Discussions**: Start a discussion on GitHub
- **Email**: <jason@example.com> (for sensitive topics)

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

Thank you for contributing to Lugar! 🏠
