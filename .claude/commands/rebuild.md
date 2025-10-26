Rebuild Docker images and restart services after code changes.

Steps:

1. **Detect which files changed** (helpful context):

   ```bash
   git status --short
   git diff --name-only
   ```

2. **Show what will be rebuilt**:

   ```
   Rebuilding Docker services...

   Changed files detected:
   - src/scrapers/idealista.py
   - src/telegram/bot.py

   This will:
   1. Rebuild Docker images with latest code
   2. Restart all services
   3. Preserve database data
   ```

3. **Rebuild and restart**:

   ```bash
   docker-compose up -d --build
   ```

4. **Wait for services to start** (with progress indicator):

   ```bash
   echo "Waiting for services to be ready..."
   sleep 5
   docker-compose ps
   ```

5. **Run quick health checks**:

   ```bash
   # Check database
   docker-compose exec postgres pg_isready -U postgres

   # Check API (if running)
   curl -f http://localhost:8000/health 2>/dev/null || echo "API not enabled"
   ```

6. **Show recent logs** (last 10 lines per service):

   ```bash
   docker-compose logs --tail=10
   ```

7. **Display success summary**:

   ```
   ✓ Services rebuilt and restarted!

   Running services:
   - telegram-bot (✓ healthy)
   - scraper-worker (✓ healthy)
   - postgres (✓ healthy)

   View logs: /logs [service-name]
   Run tests: /test-pattern all
   ```

**When to use:**

- After modifying Python code (src/)
- After changing requirements.txt
- After updating Dockerfile or docker-compose.yml
- When services aren't reflecting latest code changes

**Note:** This preserves database data. To start fresh, use:

```
/dev-down --clean
/dev-up
```
