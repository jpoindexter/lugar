Update worktree branch with latest changes from main.

This is essential for keeping feature branches up-to-date and avoiding large merge conflicts.

Parse $ARGUMENTS:

- Worktree name: database, scrapers, ai-agents, telegram-bot (required)
- `--rebase` flag (optional) - Use rebase instead of merge

Steps:

1. **Navigate to worktree**:

   ```bash
   cd .trees/$WORKTREE_NAME
   ```

2. **Stash uncommitted changes** (if any):

   ```bash
   # Check for uncommitted changes
   if git status --porcelain | grep -q .; then
     echo "Stashing uncommitted changes..."
     git stash push -m "Auto-stash before sync $(date)"
     STASHED=true
   fi
   ```

3. **Fetch latest main**:

   ```bash
   git fetch origin main
   ```

4. **Show what will be merged**:

   ```bash
   echo "Changes in main since your branch:"
   git log HEAD..origin/main --oneline --no-merges

   echo ""
   echo "Files that will be updated:"
   git diff HEAD...origin/main --name-status
   ```

5. **Merge or rebase**:

   **If --rebase flag:**

   ```bash
   echo "Rebasing onto main..."
   git rebase origin/main
   ```

   **Default (merge):**

   ```bash
   echo "Merging main into feature branch..."
   git merge origin/main --no-edit
   ```

6. **Handle conflicts** (if any):

   ```bash
   if git status | grep -q "Unmerged paths"; then
     echo "⚠️  Merge conflicts detected!"
     echo ""
     echo "Conflicting files:"
     git diff --name-only --diff-filter=U

     echo ""
     echo "Resolve conflicts manually, then:"
     echo "  git add <resolved-files>"
     echo "  git merge --continue  (if merging)"
     echo "  git rebase --continue (if rebasing)"
     echo ""
     echo "Or abort:"
     echo "  git merge --abort  / git rebase --abort"

     exit 1
   fi
   ```

7. **Pop stash** (if we stashed earlier):

   ```bash
   if [[ "$STASHED" == "true" ]]; then
     echo "Restoring stashed changes..."
     git stash pop
   fi
   ```

8. **Run quick tests** (verify merge didn't break anything):

   ```bash
   echo "Running quick tests to verify merge..."

   # Run relevant tests based on worktree
   if [[ "$WORKTREE_NAME" == "scrapers" ]]; then
     pytest tests/test_scrapers.py -x  # Stop on first failure
   elif [[ "$WORKTREE_NAME" == "ai-agents" ]]; then
     pytest tests/test_ai.py -x
   elif [[ "$WORKTREE_NAME" == "telegram-bot" ]]; then
     pytest tests/test_telegram.py -x
   else
     pytest -x  # All tests
   fi
   ```

9. **Display success summary**:

   ```
   ✓ Worktree synced with main!

   Worktree: $WORKTREE_NAME
   Merged commits: $(git log HEAD@{1}..HEAD --oneline | wc -l)
   Tests: ✓ Passing

   Latest changes from main:
   $(git log HEAD@{1}..HEAD --oneline --no-merges | head -5)

   You're now up-to-date with main.

   Continue working or push changes:
   - /ship $WORKTREE_NAME
   ```

**Examples:**

- `/sync-worktree scrapers` → Merge main into scrapers
- `/sync-worktree ai-agents --rebase` → Rebase ai-agents onto main

**When to use:**

- Daily (or every few hours) to stay current with main
- Before creating a PR
- After another feature merges to main
- When you get merge conflict warnings

**Time saved:** ~5-8 minutes per sync (vs manual fetch/merge/test)
