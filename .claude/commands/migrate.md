Perform database migration: $ARGUMENTS

Parse the action:

- "up" or "upgrade" → Apply pending migrations
- "create <description>" → Generate new migration
- "down" or "downgrade" → Rollback last migration
- "status" or "current" → Show current version
- "history" → Show migration history

Steps:

1. **Safety checks**:
   - Verify DATABASE_URL is set
   - Warn if on production database
   - Show current migration status

2. **Execute the requested action**:

   **For "up":**

   ```bash
   docker-compose --profile migrate up
   # OR if running manually:
   alembic upgrade head
   ```

   **For "create <description>":**

   ```bash
   # First, show what models have changed
   # Then create migration:
   alembic revision --autogenerate -m "<description>"
   # Open the generated file for review
   ```

   **For "down":**

   ```bash
   # Show what will be rolled back
   alembic current
   # Confirm with user, then:
   alembic downgrade -1
   ```

   **For "status":**

   ```bash
   alembic current
   docker-compose exec postgres psql -U postgres lugar -c "\dt"
   ```

   **For "history":**

   ```bash
   alembic history --verbose
   ```

3. **Verify success**:
   - Show new migration version
   - Check database tables exist
   - Run a test query if applicable

4. **Suggest next steps**:
   - If created migration: "Review migrations/<file>.py before applying"
   - If upgraded: "Restart services to use new schema"
