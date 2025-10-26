# Product Requirements Document (PRD)

# Lugar MVP - Barcelona Apartment Finder

**Version**: 1.0.0
**Status**: Draft
**Target**: AI Coding Agent Implementation
**Timeline**: MVP in 2-3 weeks

---

## Executive Summary

**What**: An automated apartment finder that scrapes Barcelona listing sites, uses AI to filter apartments based on natural language preferences, and sends instant notifications via Telegram.

**Who**: Personal tool for 2 users (you + wife) looking for apartments in Barcelona.

**Why**: Manual apartment hunting is time-consuming and you miss good listings. Lugar automates the search and only alerts you when truly good matches appear.

**MVP Goal**: Get a working system that finds and notifies about relevant apartments within 2 weeks.

---

## Product Overview

### Problem Statement

- Good apartments in Barcelona get rented within hours
- Checking multiple sites manually is time-consuming
- Hard to define exact criteria (e.g., "quiet street" isn't a filter option)
- Both you and your wife need to see the same listings

### Solution

Automated scraper + AI filtering + Telegram notifications to a shared group chat.

### Success Criteria

- ✅ Scrapes Idealista and Fotocasa every 15 minutes
- ✅ AI filters based on preferences (price, size, neighborhood, vibes)
- ✅ Sends notifications to Telegram group chat within 1 minute of finding match
- ✅ Both users can see and discuss listings
- ✅ No good matches are missed
- ✅ Low false positive rate (< 20% of notifications are irrelevant)

---

## MVP Scope

### In Scope (Must Have)

**Core Features**:

1. Scrape Idealista every 15 minutes
2. Scrape Fotocasa every 15 minutes
3. Store listings in database (dedupe by URL)
4. AI filtering with Claude API (smart matching)
5. Telegram bot sends notifications to group chat
6. Basic commands: /pause, /resume, /status
7. Track which listings you've seen

### Out of Scope (Future Versions)

**Not in MVP**:

- ❌ Web dashboard (Telegram only for MVP)
- ❌ Multiple users/multi-tenant
- ❌ More than 2 listing sources
- ❌ Price prediction ML model
- ❌ Advanced analytics
- ❌ MCP server (direct AI API calls for MVP)
- ❌ Authentication (it's personal, no auth needed)
- ❌ Chat interface (just notifications)

---

## User Stories

### Priority 1 (Critical)

**US-1: Automated Scraping**

```
As a user
I want the system to automatically check Idealista and Fotocasa every 15 minutes
So that I don't have to manually refresh listing sites
```

**Acceptance Criteria**:

- Scraper runs on schedule (every 15 minutes)
- Extracts: title, price, size, bedrooms, bathrooms, neighborhood, floor, features, URL, photos
- Handles pagination (at least first 3 pages of results)
- Deduplicates listings (same URL = same listing)
- Logs scraping activity (success/failures)

**US-2: Smart AI Filtering**

```
As a user
I want AI to understand my preferences like "quiet street" and "good natural light"
So that I only get notified about apartments that truly match my needs
```

**Acceptance Criteria**:

- AI reads my preferences from config file
- AI scores each new listing (0-100)
- Only listings scoring > 70 trigger notifications
- AI explains why it matched (brief reasoning)
- Uses Claude API (Haiku tier for cost efficiency)

**US-3: Telegram Notifications**

```
As a user
I want to receive instant Telegram messages when a good apartment is found
So that I can act quickly before it's rented
```

**Acceptance Criteria**:

- Notification includes: photo, price, size, location, key features, URL, AI reasoning
- Sent to Telegram group chat (both users see it)
- Includes timestamp showing how recently it was posted
- Formatted for mobile readability
- Delivered within 1 minute of listing being scraped

### Priority 2 (Important)

**US-4: Pause/Resume Notifications**

```
As a user
I want to pause notifications temporarily (e.g., sleeping, on vacation)
So that I don't get disturbed at inconvenient times
```

**Acceptance Criteria**:

- `/pause` command stops sending notifications
- `/resume` command resumes notifications
- Scraping continues in background (doesn't miss listings)
- Status command shows if paused

**US-5: View Status**

```
As a user
I want to check if the system is working
So that I know it's actively searching
```

**Acceptance Criteria**:

- `/status` command shows: last scrape time, listings found today, current status (running/paused)
- Bot responds within 2 seconds

**US-6: Mark Listings as Seen**

```
As a user
I want to track which listings I've already seen
So that I don't get notified about the same apartment twice
```

**Acceptance Criteria**:

- Each listing notified only once
- Database tracks "notified_at" timestamp
- Optional: `/hide <id>` command to manually hide a listing

---

## Technical Requirements

### Tech Stack

**Backend**:

- **Language**: Python 3.11+
- **Framework**: FastAPI (API endpoints, if needed later)
- **Scraping**: BeautifulSoup4 + Requests (or Playwright if JS-heavy)
- **Database**: PostgreSQL 14+ with SQLAlchemy ORM
- **Job Queue**: APScheduler (simple scheduler for MVP)
- **AI**: Claude API (Anthropic) - Haiku model
- **Telegram**: python-telegram-bot library

**Infrastructure**:

- **Local Development**: Docker Compose
- **Production**: Railway.app or Render.com (optional for MVP, can run locally)
- **Cache**: Redis (optional for MVP, can skip)

**Why These Choices**:

- Python: Best for scraping + AI integration
- FastAPI: Fast, modern, easy to extend
- PostgreSQL: Reliable, handles structured data well
- APScheduler: Simple, no separate queue service needed for MVP
- Claude Haiku: Cheap, fast, good quality

### Project Structure

```
lugar/
├── src/
│   ├── __init__.py
│   ├── config.py              # Configuration loader
│   ├── database.py            # Database connection and models
│   ├── scrapers/
│   │   ├── __init__.py
│   │   ├── base.py            # Base scraper class
│   │   ├── idealista.py       # Idealista scraper
│   │   └── fotocasa.py        # Fotocasa scraper
│   ├── ai/
│   │   ├── __init__.py
│   │   └── filter.py          # AI filtering logic
│   ├── telegram/
│   │   ├── __init__.py
│   │   └── bot.py             # Telegram bot
│   ├── scheduler.py           # Scraping scheduler
│   └── main.py                # Application entry point
├── config/
│   ├── preferences.json       # User search preferences
│   └── scrapers.json          # Scraper configurations
├── migrations/                # Database migrations (Alembic)
├── tests/
│   ├── test_scrapers.py
│   ├── test_ai_filter.py
│   └── test_telegram.py
├── docker-compose.yml         # Local development setup
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variables template
├── README.md
└── docs/
    └── PRD.md                 # This document
```

### Data Models

**Listing Model** (PostgreSQL Table):

```python
class Listing(Base):
    __tablename__ = "listings"

    id = Column(Integer, primary_key=True)
    external_id = Column(String, unique=True, nullable=False)  # From site
    url = Column(String, unique=True, nullable=False)
    source = Column(String, nullable=False)  # 'idealista' | 'fotocasa'

    # Basic Info
    title = Column(String)
    description = Column(Text)
    price = Column(Integer)  # Monthly rent in EUR
    size = Column(Integer)  # Square meters
    bedrooms = Column(Integer)
    bathrooms = Column(Integer)

    # Location
    neighborhood = Column(String)
    address = Column(String, nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # Building
    floor = Column(Integer, nullable=True)
    has_elevator = Column(Boolean, default=False)
    building_type = Column(String, nullable=True)  # 'flat', 'penthouse', etc

    # Features (JSON)
    features = Column(JSON)  # ['balcony', 'air_conditioning', 'parking', ...]

    # Photos
    photo_urls = Column(JSON)  # Array of image URLs
    main_photo_url = Column(String, nullable=True)

    # AI Analysis
    ai_score = Column(Integer, nullable=True)  # 0-100
    ai_reasoning = Column(Text, nullable=True)  # Why it matched/didn't match
    ai_analyzed_at = Column(DateTime, nullable=True)

    # Tracking
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow)
    notified_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)  # False if removed from site

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Indexes
    __table_args__ = (
        Index('idx_source_external_id', 'source', 'external_id'),
        Index('idx_neighborhood_price', 'neighborhood', 'price'),
        Index('idx_ai_score', 'ai_score'),
        Index('idx_first_seen_at', 'first_seen_at'),
    )
```

**User Preferences** (JSON Config File):

```json
{
  "criteria": {
    "price": {
      "min": 800,
      "max": 1400
    },
    "size": {
      "min": 50,
      "max": 80
    },
    "bedrooms": {
      "min": 1,
      "max": 2
    },
    "bathrooms": {
      "min": 1
    },
    "neighborhoods": [
      "Eixample",
      "Gràcia",
      "Sant Antoni",
      "Poble Sec",
      "Born"
    ],
    "exclude_neighborhoods": ["Raval"],
    "floor": {
      "min": 1,
      "preference": "higher_is_better"
    },
    "must_have": ["elevator"],
    "nice_to_have": ["balcony", "air_conditioning"],
    "deal_breakers": ["ground_floor", "studio"]
  },
  "ai_preferences": {
    "location": "Quiet street away from nightlife, close to metro, walkable to city center",
    "building": "Well-maintained, modern or recently renovated, good natural light",
    "neighborhood": "Safe, local feel (not too touristy), cafes and shops nearby",
    "deal_breakers": "Avoid very noisy streets, no apartments facing loud main roads, must have good ventilation"
  }
}
```

### Scraper Specifications

**Idealista Scraper**:

```python
class IdealistaScraper(BaseScraper):
    BASE_URL = "https://www.idealista.com"
    SEARCH_URL = "/alquiler-viviendas/barcelona-barcelona/"

    def build_search_url(self, preferences) -> str:
        # Add filters: price, size, rooms, neighborhoods
        pass

    def scrape(self) -> List[Dict]:
        # 1. Fetch HTML
        # 2. Parse with BeautifulSoup
        # 3. Extract listings from <article> tags
        # 4. For each listing:
        #    - Extract all fields
        #    - Download first photo
        # 5. Return list of dicts
        pass

    def extract_listing(self, article_element) -> Dict:
        # Parse individual listing HTML element
        pass
```

**Fotocasa Scraper**:

```python
class FotocasaScraper(BaseScraper):
    BASE_URL = "https://www.fotocasa.es"
    SEARCH_URL = "/es/alquiler/viviendas/barcelona-capital/todas-las-zonas/"

    # Similar structure to Idealista scraper
```

**Scraper Requirements**:

- Respect robots.txt
- Use realistic User-Agent header
- Add 2-5 second delay between requests
- Handle pagination (scrape 3 pages max per run)
- Handle network errors gracefully (retry 3 times)
- Log all actions (INFO level)
- Save HTML snapshots for debugging (optional)

### AI Filtering Logic

**Input**:

- Listing data (dict from database)
- User preferences (JSON config)

**Processing**:

1. **Hard Filters** (instant fail):
   - Price out of range
   - Size out of range
   - Neighborhood excluded
   - Deal breakers present

2. **AI Analysis** (if passed hard filters):
   - Send to Claude API with prompt:

   ```
   You are an apartment hunting assistant. Review this listing and determine if it matches the user's preferences.

   User Preferences:
   {preferences_json}

   Listing Details:
   {listing_json}

   Analyze:
   1. Does it match the location preferences? (quiet street, metro access, etc.)
   2. Does the building quality match preferences? (maintenance, lighting, age)
   3. Are there any red flags? (ground floor, noisy area, poor condition)
   4. Overall, how well does this listing match the user's needs?

   Respond with JSON:
   {
     "score": 0-100,
     "reasoning": "Brief explanation (2-3 sentences)",
     "highlights": ["positive point 1", "positive point 2"],
     "concerns": ["concern 1", "concern 2"]
   }
   ```

3. **Scoring**:
   - Score >= 70: Send notification
   - Score 50-69: Save but don't notify
   - Score < 50: Mark as reviewed, don't save

**Output**:

- AI score (0-100)
- AI reasoning (string)
- Decision (notify: yes/no)

### Telegram Bot Specifications

**Commands**:

```python
/start - Initialize bot
/help - Show available commands
/status - Show system status (last scrape, listings today, paused/active)
/pause - Pause notifications (scraping continues)
/resume - Resume notifications
/ping - Check if bot is alive
```

**Notification Format**:

```
🏠 **New Apartment Found!** ⭐ Score: 85/100

📍 **Gràcia, Carrer de Verdi 123**
💰 €1,150/month
📐 58m² | 🛏️ 1 bedroom | 🚿 1 bathroom
🏢 3rd floor with ✅ elevator
✨ Balcony, A/C, Furnished

🤖 **AI Analysis:**
"Great location on quiet street near metro Fontana. Building appears well-maintained with good natural light. Price is fair for the neighborhood. Slightly smaller than ideal but layout looks efficient."

🔗 [View on Idealista](https://www.idealista.com/...)
👀 Posted 12 minutes ago

---
React: ❤️ = Save | 👎 = Hide | 🔕 = Mute similar
```

**Implementation**:

- Use `python-telegram-bot` library
- Long polling (no webhook needed for MVP)
- Send to group chat ID (configured in .env)
- Include first photo from listing
- Format with Telegram Markdown

### Environment Variables

**.env file**:

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/lugar

# Telegram
TELEGRAM_BOT_TOKEN=123456789:ABCdef...
TELEGRAM_CHAT_ID=-1001234567890

# AI
ANTHROPIC_API_KEY=sk-ant-...
AI_MODEL=claude-3-haiku-20240307
AI_MATCH_THRESHOLD=70

# Scraping
SCRAPE_INTERVAL_MINUTES=15
SCRAPE_PAGES_PER_SOURCE=3
SCRAPE_TIMEOUT_SECONDS=30

# Application
LOG_LEVEL=INFO
ENVIRONMENT=development
```

---

## Implementation Plan

### Phase 1: Foundation (Days 1-2)

**Goal**: Set up project structure and basic scraping

**Tasks**:

1. Create project structure
   - Initialize git repo
   - Set up virtual environment
   - Install dependencies (requirements.txt)
   - Create config/ and src/ directories

2. Database setup
   - Create PostgreSQL database
   - Define Listing model with SQLAlchemy
   - Set up Alembic for migrations
   - Create initial migration

3. Configuration system
   - Create preferences.json template
   - Create config loader (reads JSON + .env)
   - Validate configuration on startup

4. Basic Idealista scraper
   - Implement IdealistaScraper class
   - Test: can fetch and parse 1 page of listings
   - Save raw HTML for debugging
   - Implement rate limiting

**Deliverable**: Can scrape Idealista and save raw data to database

**Test**:

```bash
python -m src.scrapers.idealista
# Should print: "Found 25 listings from Idealista"
# Database should have 25 new rows
```

### Phase 2: Complete Scraping (Days 3-4)

**Goal**: Full scraping functionality for both sites

**Tasks**:

1. Complete Idealista scraper
   - Handle pagination (3 pages)
   - Extract all required fields
   - Handle missing data gracefully
   - Deduplicate by URL

2. Implement Fotocasa scraper
   - Similar to Idealista structure
   - Test separately first
   - Handle their specific HTML structure

3. Unified scraper orchestrator
   - ScraperManager class
   - Runs both scrapers
   - Tracks last run time
   - Handles errors per-scraper (one fails, other continues)

4. Scheduling
   - Implement with APScheduler
   - Run every 15 minutes
   - Log all scraping activity

**Deliverable**: Automated scraping working for both sites

**Test**:

```bash
python -m src.scheduler
# Should run forever, scraping every 15 minutes
# Check database: new listings appear each run
```

### Phase 3: AI Filtering (Days 5-6)

**Goal**: AI-powered filtering that scores listings

**Tasks**:

1. Create AI filter module
   - Load Claude API client
   - Build prompt template
   - Parse JSON response
   - Handle API errors/retries

2. Integrate with scraper
   - After scraping, run AI filter on new listings
   - Save AI score and reasoning to database
   - Log AI API usage and costs

3. Testing and tuning
   - Test with real listings
   - Adjust prompt to improve accuracy
   - Set score threshold (default: 70)

4. Hard filters
   - Implement pre-AI filters (price, size, neighborhood)
   - Skip AI for obvious mismatches (save API costs)

**Deliverable**: AI accurately scores and explains matches

**Test**:

```bash
python -m src.ai.filter --test
# Should score 10 sample listings
# Check: scores make sense, reasoning is helpful
```

### Phase 4: Telegram Bot (Days 7-8)

**Goal**: Telegram notifications working end-to-end

**Tasks**:

1. Set up Telegram bot
   - Create bot with @BotFather
   - Get bot token and chat ID
   - Test basic message sending

2. Implement bot commands
   - /start, /help, /status
   - /pause, /resume
   - Store pause state in database or file

3. Notification formatting
   - Format message with all listing details
   - Include AI reasoning
   - Add photo
   - Add buttons (optional for MVP)

4. Integrate with scraper
   - After AI analysis, check score >= threshold
   - If yes, send Telegram notification
   - Mark listing as notified
   - Handle Telegram API errors

**Deliverable**: Complete end-to-end flow working

**Test**:

```bash
# Manually add a high-scoring listing to DB
# Should receive Telegram notification within 1 minute
```

### Phase 5: Testing and Polish (Days 9-10)

**Goal**: Production-ready MVP

**Tasks**:

1. Integration testing
   - Run full system for 24 hours
   - Verify no crashes
   - Check notification quality
   - Monitor AI costs

2. Error handling
   - Add try/catch blocks
   - Graceful degradation
   - Better logging
   - Alert on critical errors

3. Documentation
   - README with setup instructions
   - Configuration guide
   - Troubleshooting section

4. Deployment prep
   - Docker Compose file
   - Environment variable docs
   - Database backup script

**Deliverable**: Stable, production-ready MVP

**Test**:

- Run continuously for 48 hours
- Check: all features work, no crashes, notifications accurate

---

## Acceptance Criteria

### Must Pass Before Launch

1. **Scraping Works**
   - [ ] Idealista scraped successfully every 15 minutes
   - [ ] Fotocasa scraped successfully every 15 minutes
   - [ ] No crashes in 24-hour test run
   - [ ] Deduplication works (same URL not saved twice)

2. **AI Filtering Works**
   - [ ] AI scores 10 test listings accurately
   - [ ] Reasoning is helpful and accurate
   - [ ] False positive rate < 20% (manually test 20 listings)
   - [ ] No good listings missed (manually verify against sites)

3. **Telegram Works**
   - [ ] Notifications sent within 1 minute of match found
   - [ ] Both group members receive notifications
   - [ ] Photo displays correctly
   - [ ] All commands work (/pause, /resume, /status)

4. **Reliability**
   - [ ] Runs for 48 hours without manual intervention
   - [ ] Handles network errors gracefully
   - [ ] Database doesn't grow unbounded (old listings archived/deleted)

5. **Cost**
   - [ ] AI API costs < $20/month with typical usage
   - [ ] No unexpected infrastructure costs

---

## Constraints and Assumptions

### Constraints

- Budget: Aim for free tier or < $20/month
- Time: MVP in 2 weeks
- Users: Just 2 people (no multi-user support needed)
- Platform: Works on Mac locally (cloud deployment optional)

### Assumptions

- Idealista and Fotocasa HTML structure remains stable
- Both sites allow scraping (check robots.txt)
- Claude Haiku API is sufficient quality
- Telegram group chat works for both users
- New listings appear on sites frequently enough (multiple per day)

### Risks

- **Site changes HTML**: Scraper breaks → Need monitoring and quick fixes
- **Rate limiting**: Sites block our scraper → Add delays, rotate user agents
- **AI costs too high**: → Use cheaper model, reduce prompt size, add more hard filters
- **Too many notifications**: → Tune AI threshold higher

---

## Non-Functional Requirements

### Performance

- Scraping completes within 2 minutes per site
- AI analysis completes within 5 seconds per listing
- Telegram notification sent within 1 minute of match

### Reliability

- 99% uptime for scraping (occasional failures OK)
- All errors logged
- Critical errors send alert to Telegram

### Security

- API keys in .env (never committed)
- Database credentials secure
- No personal data exposed

### Maintainability

- Code documented (docstrings)
- Configuration in JSON files (easy to edit)
- Logs help debug issues

---

## Success Metrics

**Week 1 After Launch**:

- [ ] System runs without manual intervention
- [ ] At least 5 notifications sent
- [ ] At least 1 notification leads to viewing the apartment

**Month 1**:

- [ ] Successfully find and rent an apartment
- [ ] Total AI costs < $20
- [ ] Zero critical bugs or downtime

**Qualitative**:

- Notifications feel relevant (not spammy)
- Both users trust the system
- Faster than manual searching

---

## Appendix

### Example Telegram Conversation

```
[Bot] 🏠 New Apartment Found! ⭐ Score: 82/100
      [Details as shown above]

[You] "Looks good but is Carrer de Verdi quiet?"

[Wife] "I walked by there yesterday, pretty quiet actually"

[You] "Let's check it out tomorrow morning"

[You] /pause
[Bot] ⏸️ Notifications paused. Scraping continues in background.

[Next day]
[You] /resume
[Bot] ▶️ Notifications resumed. Caught up: 2 new listings while paused.
```

### Sample Preferences File

See [Technical Requirements > User Preferences](#user-preferences) above.

### Sample .env File

See [Technical Requirements > Environment Variables](#environment-variables) above.

---

## Handoff to AI Agent

**Implementation Priority Order**:

1. Database setup (Listing model)
2. Idealista scraper
3. Fotocasa scraper
4. Scraping scheduler
5. AI filter
6. Telegram bot
7. Integration and testing

**Key Files to Create**:

1. `src/database.py` - SQLAlchemy models
2. `src/scrapers/idealista.py` - Idealista scraper
3. `src/scrapers/fotocasa.py` - Fotocasa scraper
4. `src/ai/filter.py` - AI filtering logic
5. `src/telegram/bot.py` - Telegram bot
6. `src/scheduler.py` - Scraping scheduler
7. `src/main.py` - Application entry point
8. `config/preferences.json` - User preferences
9. `.env.example` - Environment variables template
10. `requirements.txt` - Python dependencies
11. `docker-compose.yml` - Local development setup
12. `README.md` - Setup and usage guide

**Start Here**:
Begin with Phase 1, Task 1: Create project structure and set up database.

---

**Questions?** Open an issue on GitHub or ask in the development channel.

**Let's build this! 🚀**
