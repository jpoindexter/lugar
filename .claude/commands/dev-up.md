Start the development environment with Docker Compose.

Steps:

1. **Start all services**:

   ```bash
   docker-compose up -d
   ```

2. **Wait for services to be ready** (check health):

   ```bash
   docker-compose ps
   ```

3. **Display service status**:
   - Show which services are running
   - Display URLs for each service:
     - API: <http://localhost:8000>
     - Web Dashboard: <http://localhost:3000> (if enabled)
     - PostgreSQL: localhost:5432
     - PgAdmin: <http://localhost:5050> (if dev-tools profile enabled)

4. **Quick health check**:

   ```bash
   # Check if database is ready
   docker-compose exec postgres pg_isready -U postgres

   # Check if services are responding
   curl -f http://localhost:8000/health || echo "API not ready yet"
   ```

5. **Show recent logs** (last 20 lines):

   ```bash
   docker-compose logs --tail=20
   ```

6. **Display success message**:

   ```
   ✓ Development environment started!

   Services running:
   - telegram-bot (monitoring Telegram)
   - scraper-worker (scraping listings every 15 min)
   - postgres (database)

   View logs: /logs [service-name]
   Stop services: /dev-down
   Rebuild after changes: /rebuild
   ```

**Optional flags from $ARGUMENTS:**

- `--profile api` → Include API server
- `--profile dev-tools` → Include PgAdmin
- `--build` → Rebuild images before starting
