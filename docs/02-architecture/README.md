# Architecture

This section explains how Lugar is designed and how its components work together.

## Overview

Lugar follows a **microservices-inspired** architecture with clear separation of concerns:

- **Web Dashboard** (Next.js) - User interface
- **API Backend** (Python FastAPI) - Core business logic
- **Telegram Bot** - Instant notifications
- **Scraper Workers** - Background job processing
- **MCP Server** - AI agent orchestration

All components communicate through a shared database and Redis cache.

## Documentation

### [System Overview](./01-system-overview.md)

High-level architecture, component relationships, and data flow.

### [Tech Stack](./02-tech-stack.md)

Detailed breakdown of technologies used and why each was chosen.

### [Data Flow](./03-data-flow.md)

How data moves through the system, from scraping to user notification.

### [Database Schema](./04-database-schema.md)

Complete database design, relationships, and indexes.

## Key Design Decisions

### Why This Architecture?

**Modularity**

- Each component can be developed, tested, and deployed independently
- Easy to swap out pieces (e.g., change from Telegram to Discord)

**Scalability**

- Background workers can scale horizontally
- Web and API can be deployed separately
- Caching reduces database load

**Cost Efficiency**

- Runs on free tiers initially
- Pay only for what you use (AI API calls)
- Can run entirely locally or in cloud

**Developer Experience**

- Hot reload in development
- Clear boundaries between components
- Type-safe APIs with OpenAPI/Prisma

## Architecture Diagrams

See [System Overview](./01-system-overview.md) for:

- Component diagram
- Deployment diagram
- Data flow diagram
- Sequence diagrams

## Performance Considerations

- **Caching**: Redis caches frequently accessed data
- **Job Queues**: BullMQ handles background processing
- **Database Indexes**: Optimized queries for large datasets
- **Connection Pooling**: Efficient database connections

## Security

- **Authentication**: JWT tokens for API access
- **Authorization**: Role-based access control
- **Data Encryption**: Sensitive data encrypted at rest
- **Rate Limiting**: Prevents abuse of scrapers and API

## Next Steps

- [Understand the Tech Stack](./02-tech-stack.md)
- [Follow Data Flow](./03-data-flow.md)
- [Review Database Design](./04-database-schema.md)

---

[← Back: Getting Started](../01-getting-started/README.md) | [Next: System Overview →](./01-system-overview.md)
