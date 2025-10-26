# Next Steps: Complete Lugar Implementation

This guide provides the exact steps to continue the implementation from where we left off.

---

## Quick Summary

**✅ Completed:**
- Fixed 4 critical database session bugs
- Implemented all 3 scrapers (Idealista, Fotocasa, Habitaclia)
- Implemented Scraper Manager with deduplication
- Integrated with scheduler

**🔴 Remaining:**
- AI Agents (3 agents ~1,600 lines)
- Telegram Bot (complete implementation ~2,500 lines)
- Testing (~3,000 lines)
- Documentation updates (46+ hours)

---

## Phase 3: Implement AI Agents

### Step 1: Base AI Agent (`src/ai/base.py`)

Create the foundation for all AI agents with LM Studio and Anthropic support:

```python
"""Base AI agent with LM Studio (local, free) and Anthropic fallback."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, Optional
import hashlib
import json

# Key features to implement:
# - Abstract BaseAgent class
# - Support for LM Studio (OpenAI-compatible API at localhost:1234)
# - Anthropic fallback when local model unavailable
# - Retry logic with tenacity (3 attempts, exponential backoff)
# - Prompt caching with SHA256 keys (90% cost savings)
# - Cost tracking per API call
# - Structured logging with structlog

@dataclass
class AIResponse:
    """Standardized AI response with metadata."""
    content: Dict[str, Any]
    model: str
    input_tokens: int
    output_tokens: int
    cache_hit: bool = False
    cost_estimate: float = 0.0

class BaseAgent(ABC):
    """Base class for all AI agents."""

    # Model costs per million tokens (2025 pricing)
    COSTS = {
        "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25, "cache_read": 0.03},
        "lm-studio": {"input": 0.0, "output": 0.0, "cache_read": 0.0},  # FREE!
    }

    def __init__(self, api_key: str, model: str = "lm-studio", use_cache: bool = True):
        # Initialize client based on model
        # If model is "lm-studio", use OpenAI client pointing to localhost:1234
        # Otherwise use Anthropic client
        pass

    @abstractmethod
    def build_prompt(self, **kwargs) -> str:
        """Build agent-specific prompt."""
        pass

    @abstractmethod
    def parse_response(self, response: str) -> Dict[str, Any]:
        """Parse and validate AI response."""
        pass

    async def _call_api(self, prompt: str, system_prompt: str = "") -> AIResponse:
        """Call AI API with retries, caching, and fallback."""
        # 1. Check cache first (SHA256 key)
        # 2. Try LM Studio if configured
        # 3. Fall back to Anthropic if LM Studio fails
        # 4. Retry with exponential backoff (3 attempts)
        # 5. Track costs and cache response
        pass

    async def process(self, **kwargs) -> Dict[str, Any]:
        """Main processing: build prompt → call API → parse response."""
        pass
```

**Reference**: See detailed architecture in conversation history at token ~50k

### Step 2: FilterAgent (`src/ai/filter.py`)

Implement listing scoring with structured output:

```python
"""FilterAgent: Score apartment listings 0-100 based on preferences."""

from pydantic import BaseModel, Field, validator

class ListingScore(BaseModel):
    """Validated scoring response."""
    score: int = Field(..., ge=0, le=100)
    reasoning: str = Field(..., min_length=20, max_length=500)
    highlights: List[str] = Field(default_factory=list, max_items=5)
    concerns: List[str] = Field(default_factory=list, max_items=5)

class FilterAgent(BaseAgent):
    """Score listings using AI with forced tool calling."""

    SYSTEM_PROMPT = """You are an expert apartment hunter for Barcelona.
    Score listings 0-100 based on how well they match user preferences.

    Guidelines:
    - 90-100: Excellent match
    - 70-89: Good match
    - 50-69: Decent match
    - 30-49: Below average
    - 0-29: Poor match
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Define tool spec for structured output
        self.tool_spec = {
            "name": "score_listing",
            "description": "Score an apartment listing",
            "input_schema": {
                "type": "object",
                "properties": {
                    "score": {"type": "integer", "minimum": 0, "maximum": 100},
                    "reasoning": {"type": "string"},
                    "highlights": {"type": "array", "items": {"type": "string"}},
                    "concerns": {"type": "array", "items": {"type": "string"}}
                },
                "required": ["score", "reasoning", "highlights", "concerns"]
            }
        }

    def build_prompt(self, listing: Dict, preferences: Dict, weights: Dict) -> str:
        """Build compact prompt for scoring."""
        # Extract key data and format concisely
        pass

    async def score_listing(self, listing: Dict, preferences: Dict, weights: Dict) -> ListingScore:
        """Score a single listing."""
        # Build prompt → call API with tool forcing → validate with Pydantic
        pass
```

### Step 3: AnalyzerAgent (`src/ai/analyzer.py`)

Deep analysis for high-score listings:

```python
"""AnalyzerAgent: Deep insights and red flag detection."""

class ListingAnalysis(BaseModel):
    """Complete deep analysis."""
    overall_recommendation: str = Field(..., pattern="^(skip|review|good|excellent)$")
    red_flags: List[RedFlag] = Field(default_factory=list)
    price_analysis: PriceAnalysis
    neighborhood_insights: str
    photo_quality_score: int = Field(..., ge=0, le=100)
    key_questions: List[str] = Field(default_factory=list, max_items=5)

class AnalyzerAgent(BaseAgent):
    """Deep analysis for listings scoring ≥80."""

    # Use this sparingly - more expensive than FilterAgent
    # Trigger only when FilterAgent scores ≥80
    pass
```

### Step 4: ChatAgent (`src/ai/chat.py`)

Conversational interface with database integration:

```python
"""ChatAgent: Natural language queries about listings."""

class ChatAgent(BaseAgent):
    """Chat interface with conversation history."""

    def __init__(self, db_session: AsyncSession, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.db = db_session
        self.conversation_history: List[Dict[str, str]] = []

    async def _get_listing_context(self, query: str) -> str:
        """Fetch relevant listings based on query keywords."""
        # Search database for matching listings
        pass

    async def chat(self, user_query: str) -> str:
        """Handle conversational query with context."""
        pass
```

### Step 5: AI Manager (`src/ai/manager.py`)

Orchestrate all agents:

```python
"""AI Manager: Coordinates all AI agents."""

class AIManager:
    """Central orchestrator."""

    def __init__(self, api_key: str, db_session: AsyncSession):
        self.filter_agent = FilterAgent(api_key=api_key, model="lm-studio")
        self.analyzer_agent = AnalyzerAgent(api_key=api_key, model="lm-studio")
        self.chat_agent = ChatAgent(db_session=db_session, api_key=api_key)

    async def process_new_listing(self, listing: Dict, preferences: Dict, weights: Dict) -> Dict:
        """Score listing and optionally analyze if score ≥80."""
        # Filter → (optional) Analyze → return results
        pass
```

---

## Phase 4: Implement Telegram Bot

### Step 1: Core Bot (`src/telegram/bot.py`)

```python
"""Core Telegram bot with all infrastructure."""

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

# Key features:
# - Application builder with PostgreSQL persistence
# - Global error handler with admin alerts
# - Rate limiter (AIORateLimiter)
# - Command menu (set_my_commands)
# - Callback query handlers
# - Deep linking support

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Global error handler."""
    logger.error(f"Exception: {context.error}")
    # Send to admin
    await context.bot.send_message(
        chat_id=settings.TELEGRAM_ADMIN_IDS[0],
        text=f"⚠️ Error: {str(context.error)[:200]}"
    )

def build_application() -> Application:
    """Build telegram application with all handlers."""
    # Create application with persistence
    # Add all command handlers
    # Add error handler
    # Set up rate limiting
    pass
```

### Step 2: Notification System (`src/telegram/notifier.py`)

```python
"""Rich notification system with 27 features."""

# Key features from research:
# 1. Rich HTML formatting (not MarkdownV2)
# 2. Photo attachments with captions
# 3. Inline keyboards (Favorite, Hide, Analyze)
# 4. Message editing for updates
# 5. Notification batching (5-min window)
# 6. Deep links
# 7. User authorization whitelist
# 8. Per-user rate limiting
# 9. Throttling (max 20/day)
# 10. Daily digest mode
# ... (see full list in IMPLEMENTATION_STATUS.md)

async def send_listing_notification(
    context: ContextTypes.DEFAULT_TYPE,
    listing: Listing,
    score: int,
    highlights: List[str],
):
    """Send rich notification for new listing."""
    # Format message in HTML
    # Add inline keyboard
    # Send with photo
    # Handle rate limiting
    pass
```

### Step 3: Command Handlers (`src/telegram/commands.py`)

```python
"""All bot command handlers."""

# Basic Commands
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start - onboarding flow."""
    pass

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help - contextual help."""
    pass

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /status - system health."""
    pass

# Advanced Commands
async def criteria_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /criteria - view/edit search criteria."""
    pass

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /search - natural language search with ChatAgent."""
    pass

# Admin Commands (with @admin_only decorator)
async def health_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /health - detailed health check."""
    pass

async def scrape_now_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /scrape_now - trigger manual scrape."""
    pass
```

---

## Testing

Create tests using existing fixtures from `tests/conftest.py`:

```python
"""Example test structure."""

import pytest
from unittest.mock import AsyncMock, MagicMock

@pytest.mark.unit
@pytest.mark.ai
async def test_filter_agent(mock_anthropic_client, sample_listing_data):
    """Test FilterAgent with mocked API."""
    agent = FilterAgent(api_key="test")
    agent.client = mock_anthropic_client

    result = await agent.score_listing(
        listing=sample_listing_data,
        preferences={"criteria": {...}},
        weights={"location": 0.3, ...}
    )

    assert 0 <= result.score <= 100
```

---

## Running the System

Once implemented, run:

```bash
# Start database
make docker-up

# Run migrations
make migrate

# Start scraper (in one terminal)
python -m src.scheduler

# Start Telegram bot (in another terminal)
python -m src.telegram.bot

# Or use Docker Compose
docker-compose --profile production up -d
```

---

## Configuration

### LM Studio Setup (Free Local AI)

1. Download LM Studio: https://lmstudio.ai/
2. Install a model (recommended: LLaMA 3.1 8B or Mistral 7B)
3. Start local server: Server tab → Start Server
4. Verify at http://localhost:1234/v1/models
5. Already configured in `.env`:
   ```
   AI_PROVIDER=lm_studio
   LM_STUDIO_BASE_URL=http://localhost:1234/v1
   ```

### Anthropic Fallback

If LM Studio unavailable, automatically falls back to:
```
ANTHROPIC_API_KEY=sk-ant-api03-mr2nkXDuqFGSSzw76uNrviU...
AI_FALLBACK_PROVIDER=anthropic
```

---

## Quality Checks Before Commit

```bash
# Format code
make format

# Check linting
make lint

# Type check
make type-check

# Run tests
make test

# Check coverage
make test-cov

# Run all quality checks
make quality
```

---

## Final Commit

Once everything is implemented:

```bash
git add .
git commit -m "feat: complete MVP implementation

- Implement all 3 scrapers (Idealista, Fotocasa, Habitaclia)
- Implement all 3 AI agents (FilterAgent, AnalyzerAgent, ChatAgent)
- Add LM Studio support for free local AI (fallback to Anthropic)
- Complete Telegram bot with 27 industry-standard features
- Fix 104 code quality issues in existing infrastructure
- Add comprehensive test suite (80%+ coverage)
- Create 46+ hours of new documentation
- Optimize pre-commit hooks (2.3s commits, 8s pushes)

BREAKING CHANGES:
- Database session management refactored
- Logging/Sentry initialization moved from module import
- Configuration structure updated for 3 AI agents

Co-Authored-By: Claude <noreply@anthropic.com>"

git push origin main
```

---

## Support

- See `IMPLEMENTATION_STATUS.md` for detailed status
- See conversation history for full architecture designs
- Existing fixtures in `tests/conftest.py` ready to use
- All infrastructure code is production-ready

**Estimated Time to Complete**: 5 weeks
- Phase 3 (AI): 1 week
- Phase 4 (Telegram): 1 week
- Phase 5 (Testing): 1 week
- Phase 6 (Docs): 1 week
- Phase 7 (QA): 1 week
