"""
Pytest configuration and shared fixtures for Lugar tests.

Provides fixtures for:
- Database sessions (in-memory SQLite for testing)
- Mock API responses (AI, Telegram)
- Test data factories (listings, users)
- Async support
"""

import asyncio
from collections.abc import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from faker import Faker
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session, sessionmaker


# Import these once src/database.py is created
# from src.database import Base
# from src.main import app

fake = Faker()


# ============================================================================
# Event Loop Configuration
# ============================================================================


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Database Fixtures
# ============================================================================


@pytest.fixture(scope="function")
def db_engine() -> Generator:
    """Create in-memory SQLite engine for testing."""
    engine = create_engine("sqlite:///:memory:", echo=False)
    # Uncomment when src/database.py exists:
    # Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(db_engine) -> Generator[Session, None, None]:
    """Create database session for tests."""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest_asyncio.fixture(scope="function")
async def async_db_engine() -> AsyncGenerator:
    """Create async in-memory SQLite engine for testing."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    # Uncomment when src/database.py exists:
    # async with engine.begin() as conn:
    #     await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def async_db_session(async_db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create async database session for tests."""
    AsyncSessionLocal = sessionmaker(async_db_engine, class_=AsyncSession, expire_on_commit=False)
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.rollback()
            await session.close()


# ============================================================================
# API Client Fixtures
# ============================================================================


@pytest_asyncio.fixture
async def api_client() -> AsyncGenerator[AsyncClient, None]:
    """Create async HTTP client for FastAPI testing."""
    # Uncomment when src/main.py exists:
    # async with AsyncClient(app=app, base_url="http://test") as client:
    #     yield client
    async with AsyncClient(base_url="http://test") as client:
        yield client


# ============================================================================
# Mock AI API Fixtures
# ============================================================================


@pytest.fixture
def mock_anthropic_response() -> dict:
    """Mock Anthropic Claude API response."""
    return {
        "id": "msg_test123",
        "type": "message",
        "role": "assistant",
        "content": [{"type": "text", "text": "Test AI response"}],
        "model": "claude-3-haiku-20240307",
        "stop_reason": "end_turn",
        "usage": {"input_tokens": 10, "output_tokens": 20},
    }


@pytest.fixture
def mock_openai_response() -> dict:
    """Mock OpenAI GPT API response."""
    return {
        "id": "chatcmpl-test123",
        "object": "chat.completion",
        "created": 1234567890,
        "model": "gpt-3.5-turbo",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": "Test AI response"},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
    }


@pytest.fixture
def mock_ai_client() -> MagicMock:
    """Mock AI client (Anthropic/OpenAI)."""
    client = MagicMock()
    client.messages.create = AsyncMock(return_value=MagicMock(score=75, reasoning="Test"))
    return client


# ============================================================================
# Mock Telegram Fixtures
# ============================================================================


@pytest.fixture
def mock_telegram_bot() -> MagicMock:
    """Mock Telegram Bot instance."""
    bot = MagicMock()
    bot.send_message = AsyncMock()
    bot.send_photo = AsyncMock()
    bot.get_me = AsyncMock(return_value=MagicMock(username="lugar_bot"))
    return bot


@pytest.fixture
def mock_telegram_update() -> MagicMock:
    """Mock Telegram Update object."""
    update = MagicMock()
    update.message.chat.id = 123456789
    update.message.text = "/start"
    update.message.from_user.id = 987654321
    update.message.from_user.username = "testuser"
    return update


# ============================================================================
# Test Data Fixtures
# ============================================================================


@pytest.fixture
def sample_listing_data() -> dict:
    """Generate sample apartment listing data."""
    return {
        "external_id": f"test_{fake.uuid4()}",
        "source": "idealista",
        "url": fake.url(),
        "title": f"{fake.random_int(min=1, max=4)} bedroom apartment in Eixample",
        "description": fake.text(max_nb_chars=200),
        "price": fake.random_int(min=800, max=2000),
        "size": fake.random_int(min=40, max=120),
        "bedrooms": fake.random_int(min=1, max=4),
        "bathrooms": fake.random_int(min=1, max=2),
        "neighborhood": fake.random_element(elements=("Eixample", "Gràcia", "Sants", "Born")),
        "address": fake.address(),
        "latitude": 41.3851 + fake.random.uniform(-0.05, 0.05),
        "longitude": 2.1734 + fake.random.uniform(-0.05, 0.05),
        "features": fake.random_elements(
            elements=("elevator", "balcony", "A/C", "heating", "parking"),
            length=fake.random_int(min=1, max=4),
            unique=True,
        ),
        "photos": [fake.image_url() for _ in range(fake.random_int(min=1, max=5))],
        "available_from": fake.date_this_month(),
    }


@pytest.fixture
def sample_user_preferences() -> dict:
    """Generate sample user search preferences."""
    return {
        "criteria": {
            "price": {"min": 800, "max": 1400},
            "size": {"min": 50},
            "bedrooms": {"min": 1},
            "neighborhoods": ["Eixample", "Gràcia", "Sants"],
            "features": {"required": ["elevator"], "preferred": ["balcony", "A/C"]},
            "natural_language": [
                "Must have balcony or terrace",
                "Prefer quiet streets",
                "Close to metro stations",
            ],
        },
        "notification_threshold": 70,
    }


# ============================================================================
# Mock HTTP Response Fixtures
# ============================================================================


@pytest.fixture
def mock_idealista_html() -> str:
    """Mock HTML response from Idealista listing page."""
    return """
    <html>
        <body>
            <article class="item">
                <div class="item-info-container">
                    <a class="item-link" href="/inmueble/12345/">
                        <span class="item-price">1.200 €/mes</span>
                    </a>
                    <div class="item-detail">
                        <span>60 m²</span>
                        <span>2 hab.</span>
                        <span>1 baño</span>
                    </div>
                    <span class="item-title">Apartment in Eixample</span>
                    <p class="item-description">Beautiful apartment with balcony</p>
                </div>
            </article>
        </body>
    </html>
    """


@pytest.fixture
def mock_fotocasa_html() -> str:
    """Mock HTML response from Fotocasa listing page."""
    return """
    <html>
        <body>
            <div class="re-CardPackPremium">
                <a href="/piso/barcelona/12345">
                    <span class="re-CardPrice">1.200€</span>
                </a>
                <div class="re-CardFeatures">
                    <span>60m²</span>
                    <span>2 hab.</span>
                    <span>1 baño</span>
                </div>
                <h3 class="re-CardTitle">Piso en Eixample</h3>
                <p class="re-CardDescription">Hermoso piso con balcón</p>
            </div>
        </body>
    </html>
    """


# ============================================================================
# Rate Limiting Fixtures
# ============================================================================


@pytest.fixture
def mock_rate_limiter() -> AsyncMock:
    """Mock aiolimiter rate limiter for testing without delays."""
    limiter = AsyncMock()
    limiter.acquire = AsyncMock()
    return limiter


# ============================================================================
# Environment/Config Fixtures
# ============================================================================


@pytest.fixture
def mock_env_vars(monkeypatch) -> None:
    """Set mock environment variables for testing."""
    monkeypatch.setenv("DATABASE_URL", "sqlite:///:memory:")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test_token_123456789")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456789")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test_anthropic_key")
    monkeypatch.setenv("OPENAI_API_KEY", "test_openai_key")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("SCRAPE_INTERVAL_MINUTES", "30")
    monkeypatch.setenv("NOTIFICATION_THRESHOLD", "70")


# ============================================================================
# VCR.py Configuration for HTTP Recording/Replay
# ============================================================================


@pytest.fixture(scope="module")
def vcr_config() -> dict:
    """
    VCR.py configuration for recording/replaying HTTP interactions.

    Filters sensitive data from cassettes:
    - Authorization headers
    - API keys in query params
    - Cookies and tokens
    """
    return {
        # Filter sensitive request headers
        "filter_headers": [
            "authorization",
            "cookie",
            "x-api-key",
            "user-agent",  # Randomized, causes cassette mismatches
        ],
        # Filter sensitive query parameters
        "filter_query_parameters": [
            "api_key",
            "token",
            "apikey",
        ],
        # Filter sensitive POST data
        "filter_post_data_parameters": [
            "password",
            "secret",
            "api_key",
        ],
        # Match requests on method, scheme, host, port, path, query
        "match_on": ["method", "scheme", "host", "port", "path", "query"],
        # Cassette storage directory
        "cassette_library_dir": "tests/cassettes",
        # Record mode (once = only if cassette doesn't exist)
        "record_mode": "once",
    }


@pytest.fixture
def vcr_cassette_dir(request) -> str:
    """Return cassette directory for current test."""
    test_dir = request.node.fspath.dirname
    test_name = request.node.name
    return f"{test_dir}/cassettes/{test_name}"


# ============================================================================
# respx - httpx Mocking Fixtures
# ============================================================================


@pytest.fixture
def mock_httpx_client():
    """
    Create respx mock router for httpx requests.

    Usage:
        def test_scraper(mock_httpx_client):
            mock_httpx_client.get("https://idealista.com/search").mock(
                return_value=httpx.Response(200, text="<html>...</html>")
            )
    """
    import respx

    with respx.mock:
        yield respx


# ============================================================================
# Enhanced Telegram Bot Fixtures
# ============================================================================


@pytest.fixture
def mock_telegram_update_with_args() -> MagicMock:
    """
    Mock Telegram Update with command arguments (e.g., /pause 2h).

    Returns unfrozen Update object (required for python-telegram-bot v20.8+).
    """
    from telegram import Chat, Message, Update, User

    user = User(id=123456789, first_name="Test", is_bot=False)
    chat = Chat(id=123456789, type="group")
    message = Message(
        message_id=1,
        date=None,
        chat=chat,
        from_user=user,
        text="/pause 2h",
    )
    message._unfreeze()  # Required for ptb v20.x
    update = Update(update_id=1, message=message)
    update._unfreeze()
    return update


@pytest.fixture
def mock_callback_query() -> MagicMock:
    """
    Mock Telegram CallbackQuery (inline button press).

    Returns unfrozen CallbackQuery for testing inline keyboard handlers.
    """
    from telegram import CallbackQuery, Chat, Message, Update, User

    user = User(id=123456789, first_name="Test", is_bot=False)
    chat = Chat(id=123456789, type="group")
    message = Message(message_id=1, date=None, chat=chat, from_user=user, text="Original message")
    message._unfreeze()

    callback_query = CallbackQuery(
        id="callback_123",
        from_user=user,
        chat_instance="instance_123",
        data="favorite_12345",  # Callback data
        message=message,
    )
    callback_query._unfreeze()

    update = Update(update_id=2, callback_query=callback_query)
    update._unfreeze()
    return update


# ============================================================================
# Time Mocking for APScheduler Tests
# ============================================================================


@pytest.fixture
def frozen_time():
    """
    Freeze time for testing scheduled tasks.

    Usage:
        def test_scheduler(frozen_time):
            frozen_time.freeze("2024-01-01 12:00:00")
            # Run scheduler
            frozen_time.tick(delta=timedelta(minutes=15))
            # Verify task ran
    """
    from freezegun import freeze_time

    with freeze_time("2024-01-01 12:00:00") as frozen:
        yield frozen


# ============================================================================
# Docker PostgreSQL Fixture (for integration tests)
# ============================================================================


@pytest.fixture(scope="session")
def docker_postgres_config():
    """
    Configuration for Docker PostgreSQL container.

    Used by pytest-docker to spin up test database.
    """
    return {
        "image": "postgres:14-alpine",
        "environment": {
            "POSTGRES_DB": "lugar_test",
            "POSTGRES_USER": "postgres",
            "POSTGRES_PASSWORD": "password",
        },
        "ports": {
            "5432/tcp": None,  # Random port
        },
    }
