Complete feature delivery workflow: format → test → commit → push → create PR.

This is the most comprehensive workflow command, automating the entire feature delivery process.

Parse $ARGUMENTS for worktree name (optional):

- If provided: Use specified worktree (database, scrapers, ai-agents, telegram-bot)
- If omitted: Auto-detect from current working directory

Steps:

1. **Determine worktree context**:

   ```bash
   # Get current directory
   pwd

   # If in .trees/scrapers → worktree=scrapers
   # If in .trees/database → worktree=database
   # etc.
   ```

2. **Pre-flight checks**:
   - Verify we're in a worktree (not main branch)
   - Check there are changes to commit
   - Verify tests exist for modified code

3. **Format code**:

   ```bash
   echo "Step 1/7: Formatting code..."
   black src/ tests/
   ```

4. **Run tests on relevant scope**:

   ```bash
   echo "Step 2/7: Running tests..."

   # Determine test scope based on worktree
   if [[ "$worktree" == "scrapers" ]]; then
     pytest tests/test_scrapers.py -v
   elif [[ "$worktree" == "ai-agents" ]]; then
     pytest tests/test_ai.py tests/test_filter.py -v
   elif [[ "$worktree" == "telegram-bot" ]]; then
     pytest tests/test_telegram.py -v
   else
     pytest -v  # Run all tests
   fi
   ```

5. **Stage all changes**:

   ```bash
   echo "Step 3/7: Staging changes..."
   git add .
   ```

6. **Create conventional commit**:

   ```bash
   echo "Step 4/7: Creating commit..."

   # Use our existing /commit-lugar command
   # It auto-detects scope from files
   # Examples:
   # - src/scrapers/ → feat(scraper): <description>
   # - src/ai/ → feat(ai): <description>
   # - src/telegram/ → feat(telegram): <description>
   ```

   Prompt user for commit message if not provided in $ARGUMENTS.

7. **Push to remote**:

   ```bash
   echo "Step 5/7: Pushing to remote..."

   # Get current branch name
   BRANCH=$(git branch --show-current)

   # Push with upstream tracking
   git push -u origin $BRANCH
   ```

8. **Create GitHub PR**:

   ```bash
   echo "Step 6/7: Creating pull request..."

   # Auto-generate PR body based on commits
   gh pr create --title "$PR_TITLE" --body "$(cat <<'EOF'
   ## Summary
   $(git log main..HEAD --pretty=format:"- %s")

   ## Changes
   $(git diff main...HEAD --stat)

   ## Test Results
   ✓ All tests passing

   ## Checklist
   - [x] Code formatted with black
   - [x] Tests passing
   - [x] Conventional commit format
   - [ ] Ready for review

   🤖 Generated with [Claude Code](https://claude.com/claude-code)
   EOF
   )"
   ```

9. **Display success summary**:

   ```
   ✓ Feature shipped successfully!

   Worktree: $worktree
   Branch: $BRANCH
   Commit: $(git log -1 --oneline)
   Tests: ✓ Passing
   PR: https://github.com/USER/lugar/pull/123

   Next steps:
   - Wait for PR review
   - Once approved: /merge-feature $worktree
   - Continue work: make more changes and run /ship again
   ```

**Examples:**

- `/ship scrapers` → Ship scrapers feature
- `/ship` → Auto-detect worktree from pwd and ship

**When to use:**

- Feature is ready for review
- Tests are passing
- Want to create PR in one command
- After significant changes (1-2 hours of work)

**Time saved:** ~8-12 minutes per feature delivery (vs manual steps)
