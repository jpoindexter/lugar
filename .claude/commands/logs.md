View logs from Docker Compose services.

Parse $ARGUMENTS for service name and flags:

- Service name: `telegram-bot`, `scraper-worker`, `api`, `postgres`, `web` (optional)
- Flags: `--tail N` (show last N lines), `--follow` or `-f` (follow mode)
- Default: Show all services with follow mode

Steps:

1. **Determine which service(s) to show**:
   - If service name provided: Show only that service
   - If no service: Show all services

2. **Parse flags**:
   - Extract `--tail N` if present (default: all lines)
   - Check for `--follow` or `-f` flag (default: enabled)

3. **Build docker-compose command**:

   **All services (default):**

   ```bash
   docker-compose logs -f
   ```

   **Specific service:**

   ```bash
   docker-compose logs -f <service-name>
   ```

   **With tail limit:**

   ```bash
   docker-compose logs -f --tail=50 <service-name>
   ```

   **Without follow (one-time):**

   ```bash
   docker-compose logs --tail=100 <service-name>
   ```

4. **Display service info** (before showing logs):

   ```
   Viewing logs for: <service-name>
   Press Ctrl+C to stop following logs

   ─────────────────────────────────────
   ```

5. **Run the logs command**

**Available services:**

- `telegram-bot` - Telegram bot and notification service
- `scraper-worker` - Listing scraper (runs every 15 min)
- `api` - FastAPI web server (optional)
- `postgres` - PostgreSQL database
- `web` - Next.js web dashboard (future)

**Examples:**

- `/logs` → All services, follow mode
- `/logs telegram-bot` → Only Telegram bot logs
- `/logs scraper-worker --tail 50` → Last 50 lines from scraper
- `/logs postgres` → Database logs

**Common use cases:**

- Debugging scraper issues: `/logs scraper-worker`
- Monitoring Telegram bot: `/logs telegram-bot`
- Checking database queries: `/logs postgres`
