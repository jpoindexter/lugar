Safely merge feature branch to main with testing and validation.

This command ensures features are properly tested and merged without breaking main.

Parse $ARGUMENTS:

- Worktree name (required): database, scrapers, ai-agents, telegram-bot

Steps:

1. **Pre-merge validation**:

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║            FEATURE MERGE - Pre-flight Checks               ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   # Check if PR exists and is approved (via gh CLI)
   PR_STATUS=$(gh pr view --json state,reviewDecision)

   if [[ "$PR_STATUS" != *"APPROVED"* ]]; then
     echo "⚠️  Warning: PR not yet approved"
     echo ""
     echo "Continue anyway? (y/N)"
     # Ask for confirmation
   fi
   ```

2. **Ensure we're on main branch in main worktree**:

   ```bash
   # Navigate to main repository (not worktree)
   cd /Users/jasonpoindexter/Documents/GitHub/lugar

   # Checkout main
   git checkout main
   ```

3. **Pull latest main** (ensure we're up-to-date):

   ```bash
   echo "Pulling latest main..."
   git pull origin main
   ```

4. **Show what will be merged**:

   ```bash
   FEATURE_BRANCH="feature/$WORKTREE_NAME"

   echo "Merge preview:"
   echo "─────────────────────────────────────────────"
   echo "From: $FEATURE_BRANCH"
   echo "Into: main"
   echo ""
   echo "Commits to be merged:"
   git log main...$FEATURE_BRANCH --oneline --no-merges

   echo ""
   echo "Files changed:"
   git diff main...$FEATURE_BRANCH --name-status
   ```

5. **Merge with --no-ff** (create merge commit):

   ```bash
   echo "Merging $FEATURE_BRANCH into main..."

   git merge $FEATURE_BRANCH --no-ff --no-edit -m "Merge $FEATURE_BRANCH into main

   Merged via /merge-feature command

   🤖 Generated with [Claude Code](https://claude.com/claude-code)

   Co-Authored-By: Claude <noreply@anthropic.com>"
   ```

6. **Handle conflicts** (if any):

   ```bash
   if git status | grep -q "Unmerged paths"; then
     echo "╔═══════════════════════════════════════════════════════════════╗"
     echo "║                ⚠️  MERGE CONFLICTS DETECTED                   ║"
     echo "╚═══════════════════════════════════════════════════════════════╝"

     echo ""
     echo "Conflicting files:"
     git diff --name-only --diff-filter=U

     echo ""
     echo "Aborting merge for manual resolution."
     echo ""
     echo "To resolve conflicts:"
     echo "  1. Run: /fix-conflicts $WORKTREE_NAME"
     echo "  2. Or manually fix and run: git merge --continue"

     git merge --abort
     exit 1
   fi
   ```

7. **Run full test suite** (critical - ensure merge didn't break anything):

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║              Running Full Test Suite                        ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   # Run all tests with coverage
   pytest --cov=src --cov-report=term -v

   TEST_EXIT_CODE=$?

   if [[ $TEST_EXIT_CODE -ne 0 ]]; then
     echo ""
     echo "╔═══════════════════════════════════════════════════════════════╗"
     echo "║                  ⚠️  TESTS FAILED                            ║"
     echo "╚═══════════════════════════════════════════════════════════════╝"

     echo ""
     echo "Merge completed but tests are failing!"
     echo "Rolling back merge..."

     git reset --hard HEAD~1

     echo ""
     echo "Merge aborted. Fix tests in feature branch first:"
     echo "  cd .trees/$WORKTREE_NAME"
     echo "  /test-worktree"
     echo "  # Fix failing tests"
     echo "  /ship"

     exit 1
   fi
   ```

8. **Push to main** (if tests passed):

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║                Pushing to origin/main                        ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   git push origin main
   ```

9. **Optionally delete remote feature branch**:

   ```bash
   echo ""
   echo "Delete remote feature branch? (y/N)"
   read -r DELETE_BRANCH

   if [[ "$DELETE_BRANCH" == "y" ]]; then
     git push origin --delete $FEATURE_BRANCH
     echo "✓ Remote branch deleted"
   fi
   ```

10. **Display success summary**:

    ```
    ╔═══════════════════════════════════════════════════════════════╗
    ║              ✓ FEATURE MERGED SUCCESSFULLY                    ║
    ╚═══════════════════════════════════════════════════════════════╝

    Feature: $WORKTREE_NAME
    Branch: $FEATURE_BRANCH → main
    Commits merged: 12
    Files changed: 8
    Tests: ✓ All passing
    Pushed to: origin/main

    Merge commit: $(git log -1 --oneline)

    Next steps:
    - Update other worktrees: /sync-worktree <worktree-name>
    - Or cleanup: /clean-worktree $WORKTREE_NAME
    - Continue next feature: cd .trees/<next-worktree>
    ```

**Examples:**

- `/merge-feature scrapers` → Merge scrapers feature to main
- `/merge-feature database` → Merge database feature to main

**When to use:**

- After PR is approved
- Feature is complete and tested
- Ready to integrate into main branch

**Safety features:**

- Tests must pass before pushing
- Creates merge commit (preserves history)
- Aborts on conflicts
- Aborts on test failures
- Confirms PR approval status

**Time saved:** ~6-10 minutes per merge (automated testing + validation)
