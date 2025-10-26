# System Overview

High-level architecture and component relationships for Lugar.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         External Services                        │
├─────────────────────────────────────────────────────────────────┤
│  Idealista  │  Fotocasa  │  Claude API  │  Telegram API         │
└──────┬───────────┬─────────────┬─────────────┬──────────────────┘
       │           │             │             │
       │           │             │             │
┌──────▼───────────▼─────────────▼─────────────▼──────────────────┐
│                      Lugar Application                           │
├──────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌────────────────┐       ┌─────────────────┐                   │
│  │  Web Dashboard │       │   API Backend   │                   │
│  │    (Next.js)   │◄─────►│   (FastAPI)     │                   │
│  └────────────────┘       └────────┬────────┘                   │
│                                     │                             │
│                            ┌────────▼────────┐                   │
│  ┌────────────────┐        │  MCP Server     │                   │
│  │  Telegram Bot  │◄──────►│  (AI Agents)    │                   │
│  └────────────────┘        └────────┬────────┘                   │
│                                     │                             │
│                            ┌────────▼────────┐                   │
│                            │ Scraper Workers │                   │
│                            │  (Background)   │                   │
│                            └────────┬────────┘                   │
│                                     │                             │
├─────────────────────────────────────┼─────────────────────────────┤
│                      Data Layer     │                             │
│  ┌────────────────┐      ┌─────────▼──────┐                     │
│  │     Redis      │◄────►│  PostgreSQL    │                     │
│  │  (Cache/Queue) │      │   (Primary)    │                     │
│  └────────────────┘      └────────────────┘                     │
└──────────────────────────────────────────────────────────────────┘
```

## Component Descriptions

### Web Dashboard (Next.js)

**Purpose**: User interface for browsing and managing apartment listings.

**Responsibilities**:

- Display listings with filters and search
- User authentication and preferences
- Interactive chat interface with AI
- Saved favorites and notes
- Analytics and statistics

**Technology**: Next.js 14 (App Router), React, TypeScript, Tailwind CSS

**Communication**:

- REST API calls to FastAPI backend
- Server-side rendering for performance
- Real-time updates via WebSockets (optional)

### API Backend (FastAPI)

**Purpose**: Core business logic and data orchestration.

**Responsibilities**:

- RESTful API endpoints for web dashboard
- Authenticate and authorize requests
- Process and store listing data
- Coordinate AI analysis
- Manage user preferences and settings

**Technology**: Python 3.11+, FastAPI, Pydantic, SQLAlchemy

**Communication**:

- Exposes REST API on port 8000
- Writes to PostgreSQL
- Publishes jobs to Redis queue
- Calls MCP server for AI processing

### Telegram Bot

**Purpose**: Instant notifications and command interface.

**Responsibilities**:

- Send new listing alerts to group chat
- Handle commands (/search, /pause, /criteria)
- Interactive buttons for quick actions
- Daily summaries and statistics

**Technology**: Python, python-telegram-bot library

**Communication**:

- Polls Telegram API for messages
- Reads from PostgreSQL for listing data
- Calls API backend for actions
- Sends messages via Telegram API

### MCP Server (AI Agents)

**Purpose**: AI-powered analysis and decision-making.

**Responsibilities**:

- Smart filtering based on natural language preferences
- Listing quality analysis (red flags, highlights)
- Price prediction and market insights
- Answer user questions about listings
- Recommend best matches

**Technology**: Python, Model Context Protocol (MCP), Claude/OpenAI APIs

**Communication**:

- Exposes MCP protocol endpoints
- Called by API backend for AI tasks
- Maintains conversation context
- Caches responses in Redis

### Scraper Workers

**Purpose**: Background jobs for collecting listing data.

**Responsibilities**:

- Periodically scrape configured listing sources
- Parse HTML and extract structured data
- Detect new/updated/removed listings
- Handle rate limiting and retries
- Trigger AI analysis pipeline

**Technology**: Python, BeautifulSoup4, Playwright, BullMQ

**Communication**:

- Reads job queue from Redis
- Writes results to PostgreSQL
- Publishes events for new listings
- Respects rate limits per source

### PostgreSQL Database

**Purpose**: Persistent storage for all application data.

**Stores**:

- Listings (current and historical)
- User accounts and preferences
- Search criteria and filters
- AI analysis results
- Notification history
- System logs and metrics

**Technology**: PostgreSQL 14+, Prisma ORM

### Redis

**Purpose**: Caching and job queue management.

**Uses**:

- Cache frequent queries (listing details, user prefs)
- Job queue for scraper tasks
- Rate limiting data
- Session storage
- Real-time pub/sub for notifications

**Technology**: Redis 7+, BullMQ for jobs

## Data Flow

### New Listing Flow

```
1. Scraper Worker ──► Fetches HTML from listing site
2. Scraper Worker ──► Parses and extracts data
3. Scraper Worker ──► Saves to PostgreSQL
4. Scraper Worker ──► Publishes "new_listing" event
5. MCP Server ────────► Receives event, analyzes listing
6. MCP Server ────────► Checks against user criteria
7. MCP Server ────────► Scores and flags important details
8. API Backend ───────► If matches, prepares notification
9. Telegram Bot ──────► Sends formatted message to group
10. Web Dashboard ────► Updates live feed (if user online)
```

### User Search Flow

```
1. User ──► Opens Web Dashboard
2. Web Dashboard ──► Calls API GET /listings?filters=...
3. API Backend ──► Checks Redis cache
4. API Backend ──► If miss, queries PostgreSQL
5. API Backend ──► Returns JSON response
6. Web Dashboard ──► Renders listings with React
7. User ──► Clicks "Ask AI about this listing"
8. Web Dashboard ──► Calls API POST /chat
9. API Backend ──► Forwards to MCP Server
10. MCP Server ──► Processes with Claude API
11. MCP Server ──► Returns AI response
12. Web Dashboard ──► Displays chat message
```

## Deployment Architecture

### Local Development

```
Developer Machine
├── Terminal 1: npm run dev (Web)
├── Terminal 2: uvicorn main:app (API)
├── Terminal 3: python bot.py (Telegram)
├── Terminal 4: python worker.py (Scraper)
├── PostgreSQL (Docker or local)
└── Redis (Docker or local)
```

### Cloud Production (Railway/Render)

```
Cloud Provider
├── Web Service (Next.js)
│   └── https://lugar.app
├── API Service (FastAPI)
│   └── https://api.lugar.app
├── Worker Service (Scraper)
│   └── Background process
├── Telegram Bot Service
│   └── Background process
├── Managed PostgreSQL
│   └── Primary database
└── Managed Redis
    └── Cache and queues
```

## Communication Patterns

### Synchronous (REST)

- Web Dashboard ↔ API Backend
- Telegram Bot → API Backend (for actions)
- MCP Server ← API Backend (AI requests)

### Asynchronous (Jobs)

- Scraper Workers ← Redis Queue
- Event-driven notifications
- Background AI analysis

### Real-time (WebSocket) - Optional

- Live listing updates
- Chat message streaming
- Status notifications

## Security Architecture

### Authentication Flow

```
1. User logs in via Web Dashboard
2. API Backend validates credentials
3. API Backend generates JWT token
4. Web Dashboard stores token in httpOnly cookie
5. All subsequent requests include token
6. API Backend validates token on each request
```

### Authorization Levels

- **Public**: View listings (no auth)
- **User**: Save favorites, preferences, chat
- **Admin**: Manage scrapers, view logs, system config

### Data Protection

- **In Transit**: HTTPS/TLS for all external communication
- **At Rest**: Encrypted database fields for sensitive data
- **API Keys**: Environment variables, never committed
- **Rate Limiting**: Per-IP and per-user limits

## Scalability Considerations

### Horizontal Scaling

**Can Scale**:

- Web Dashboard (stateless Next.js instances)
- API Backend (stateless FastAPI instances)
- Scraper Workers (multiple workers, queue-based)

**Single Instance**:

- Telegram Bot (single bot token)
- PostgreSQL (primary, with read replicas)
- Redis (with clustering for high traffic)

### Performance Optimization

**Caching Strategy**:

- Listing details: 1 hour
- Search results: 15 minutes
- AI responses: 24 hours
- User sessions: Duration of session

**Database Optimization**:

- Indexes on frequently queried fields
- Materialized views for analytics
- Archival of old listings (> 6 months)

**Queue Management**:

- Priority queue for urgent scrapes
- Rate limiting per source
- Retry with exponential backoff

## Monitoring and Observability

### Metrics to Track

**Application**:

- Listings scraped per hour
- AI API costs
- User engagement metrics
- Error rates by component

**Infrastructure**:

- API response times
- Database query performance
- Redis cache hit rate
- Worker job processing time

**Business**:

- New listings per day
- Match rate (listings that meet criteria)
- Average time to notification
- User satisfaction (saved vs hidden)

### Logging Strategy

**Structured Logs**:

```json
{
  "timestamp": "2025-10-25T10:30:00Z",
  "level": "INFO",
  "component": "scraper",
  "source": "idealista",
  "event": "new_listing_found",
  "listingId": "12345",
  "price": 1200,
  "neighborhood": "Eixample"
}
```

**Log Levels**:

- DEBUG: Detailed execution flow
- INFO: Important events (new listing, user action)
- WARN: Recoverable errors (retry, fallback)
- ERROR: Failures requiring attention

## Disaster Recovery

### Backup Strategy

**Database**:

- Automated daily backups
- Point-in-time recovery
- Backup retention: 30 days

**Configuration**:

- All config in version control
- Environment variables documented
- Secrets in secure vault

### Failure Scenarios

**Database Down**:

- API returns cached data
- New listings queued for later processing
- Graceful degradation

**AI API Unavailable**:

- Fall back to rule-based filtering
- Queue AI analysis for retry
- Continue notifying high-confidence matches

**Scraper Blocked**:

- Switch to backup scraper
- Alert admins via Telegram
- Reduce scrape frequency

## Next Steps

- [Understand Tech Stack Choices](./02-tech-stack.md)
- [Follow Data Flow in Detail](./03-data-flow.md)
- [Explore Database Schema](./04-database-schema.md)

---

[← Back: Architecture](./README.md) | [Next: Tech Stack →](./02-tech-stack.md)
