Stop the development environment and optionally clean up data.

Parse $ARGUMENTS for flags:

- `--clean` or `--volumes` or `-v` → Remove volumes (deletes all database data)
- Default: Keep data for next startup

Steps:

1. **Show what will be stopped**:

   ```bash
   docker-compose ps
   ```

2. **Stop services based on flags**:

   **If --clean flag:**

   ```bash
   # Warn user about data deletion
   echo "⚠️  WARNING: This will delete all database data!"
   echo "Services will be stopped and volumes removed."
   echo ""
   echo "To keep data, run: /dev-down (without --clean)"

   # Stop and remove volumes
   docker-compose down -v
   ```

   **Default (no flags):**

   ```bash
   # Stop but keep data
   docker-compose down
   ```

3. **Display stopped services**:
   - List which services were stopped
   - Show volume status (kept or removed)

4. **Show cleanup summary**:

   **If data kept:**

   ```
   ✓ Development environment stopped

   Stopped services:
   - telegram-bot
   - scraper-worker
   - postgres

   Database data preserved in Docker volumes.

   Restart: /dev-up
   ```

   **If data removed:**

   ```
   ✓ Development environment stopped and cleaned

   Stopped services:
   - telegram-bot
   - scraper-worker
   - postgres

   ⚠️  All database data has been deleted!

   Next startup: /dev-up (will need fresh database setup)
   ```

**Examples:**

- `/dev-down` → Stop services, keep data
- `/dev-down --clean` → Stop services, delete all data
