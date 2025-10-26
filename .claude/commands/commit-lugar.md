Create a conventional commit: $ARGUMENTS

Steps:

1. **Analyze staged changes**:

   ```bash
   git status
   git diff --cached --name-only
   ```

2. **Detect scope from files changed**:
   - `src/scrapers/` → scope: "scraper" or specific scraper name
   - `src/ai/` → scope: "ai"
   - `src/telegram/` → scope: "telegram"
   - `src/database.py` or `migrations/` → scope: "db"
   - `tests/` → scope: "test"
   - `docs/` → scope: "docs"
   - Multiple scopes → use most relevant or omit scope

3. **Parse commit type from message**:
   - If message starts with type (feat, fix, docs, etc.) → use it
   - Otherwise, infer:
     - New files → "feat"
     - Modified existing → "fix" or "refactor"
     - Tests only → "test"
     - Docs only → "docs"

4. **Build commit message**:

   ```
   <type>(<scope>): <description>

   🤖 Generated with [Claude Code](https://claude.com/claude-code)

   Co-Authored-By: Claude <noreply@anthropic.com>
   ```

5. **Show preview** and ask for confirmation

6. **Execute commit**:

   ```bash
   git commit -m "$(cat <<'EOF'
   <formatted message>
   EOF
   )"
   ```

7. **Post-commit actions**:
   - Show git log to confirm
   - Suggest: "Run /test-pattern all before pushing"
   - If no tests for changed code: "Consider adding tests"

Examples:

- `/commit-lugar add fotocasa scraper` → `feat(scraper): add fotocasa scraper`
- `/commit-lugar fix price parsing bug` → `fix(scraper): fix price parsing bug`
- `/commit-lugar update AI prompts` → `feat(ai): update AI prompts`
