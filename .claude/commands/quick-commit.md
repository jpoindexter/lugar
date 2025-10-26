Fast commit and push for small changes (docs, config, minor fixes).

This skips PR creation - use for small, non-breaking changes that don't need review.

Parse $ARGUMENTS for commit message.

Steps:

1. **Quick validation**:

   ```bash
   # Check there are changes to commit
   if ! git status --porcelain | grep -q .; then
     echo "No changes to commit."
     exit 0
   fi
   ```

2. **Format code** (quick pass):

   ```bash
   echo "Formatting code..."
   black src/ tests/ --quiet
   ```

3. **Quick lint check** (don't block on minor issues):

   ```bash
   echo "Running quick lint check..."

   # Only check modified files
   MODIFIED_FILES=$(git diff --name-only --diff-filter=ACM | grep -E '\.py$')

   if [[ -n "$MODIFIED_FILES" ]]; then
     flake8 $MODIFIED_FILES --max-line-length=100 || true
   fi
   ```

4. **Stage all changes**:

   ```bash
   git add .
   ```

5. **Determine commit type and scope from message**:

   ```bash
   MESSAGE="$ARGUMENTS"

   # Auto-detect type if not specified
   if [[ "$MESSAGE" != *":"* ]]; then
     # Infer type from changed files
     if git diff --cached --name-only | grep -q "docs/"; then
       TYPE="docs"
     elif git diff --cached --name-only | grep -q "config/"; then
       TYPE="config"
     elif git diff --cached --name-only | grep -q "tests/"; then
       TYPE="test"
     elif git diff --cached --name-only | grep -q "README"; then
       TYPE="docs"
     else
       TYPE="chore"
     fi

     # Auto-detect scope
     if git diff --cached --name-only | grep -q "src/scrapers/"; then
       SCOPE="scraper"
     elif git diff --cached --name-only | grep -q "src/ai/"; then
       SCOPE="ai"
     elif git diff --cached --name-only | grep -q "src/telegram/"; then
       SCOPE="telegram"
     elif git diff --cached --name-only | grep -q "src/database.py\|migrations/"; then
       SCOPE="db"
     else
       SCOPE=""
     fi

     # Build full commit message
     if [[ -n "$SCOPE" ]]; then
       FULL_MESSAGE="$TYPE($SCOPE): $MESSAGE"
     else
       FULL_MESSAGE="$TYPE: $MESSAGE"
     fi
   else
     # Message already has type:scope format
     FULL_MESSAGE="$MESSAGE"
   fi
   ```

6. **Create commit**:

   ```bash
   git commit -m "$(cat <<EOF
   $FULL_MESSAGE

   🤖 Generated with [Claude Code](https://claude.com/claude-code)

   Co-Authored-By: Claude <noreply@anthropic.com>
   EOF
   )"
   ```

7. **Push to current branch**:

   ```bash
   BRANCH=$(git branch --show-current)

   echo "Pushing to $BRANCH..."
   git push origin $BRANCH
   ```

8. **Display success message**:

   ```
   ✓ Quick commit successful!

   Commit: $(git log -1 --oneline)
   Branch: $BRANCH
   Pushed: ✓

   Note: PR not created (use /ship for full feature delivery)

   Files committed:
   $(git diff --name-only HEAD~1..HEAD | head -5)

   Next:
   - Continue working
   - Or create PR manually: gh pr create
   - Or ship feature: /ship
   ```

**Examples:**

- `/quick-commit update readme` → `docs: update readme`
- `/quick-commit fix typo in config` → `config: fix typo in config`
- `/quick-commit feat(scraper): add rate limiting` → Uses provided format

**When to use:**

- Documentation updates
- Config file tweaks
- Minor bug fixes
- Typo corrections
- README updates
- Small refactoring

**When NOT to use:**

- New features (use /ship)
- Breaking changes (use /ship + PR)
- Database migrations (use /ship)
- Changes needing review (use /ship)

**Time saved:** ~3-4 minutes per small commit (vs manual format/commit/push)
