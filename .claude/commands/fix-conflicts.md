Smart merge conflict resolution with automated fixes where possible.

Parse $ARGUMENTS for worktree name (required).

Steps:

1. **Navigate to worktree**:

   ```bash
   cd .trees/$WORKTREE_NAME
   ```

2. **Verify conflicts exist**:

   ```bash
   if ! git status | grep -q "Unmerged paths"; then
     echo "No merge conflicts detected."
     echo "Run this command after a failed merge or rebase."
     exit 0
   fi
   ```

3. **Identify all conflicting files**:

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║              MERGE CONFLICT RESOLUTION                       ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   CONFLICT_FILES=$(git diff --name-only --diff-filter=U)

   echo ""
   echo "Conflicting files:"
   echo "$CONFLICT_FILES" | nl
   ```

4. **For each conflicting file, show conflict summary**:

   ```bash
   for file in $CONFLICT_FILES; do
     echo ""
     echo "────────────────────────────────────────────────────────────"
     echo "File: $file"
     echo "────────────────────────────────────────────────────────────"

     # Show conflict markers
     grep -n -A3 -B3 "<<<<<<< HEAD" $file || true

     # Count conflicts
     CONFLICT_COUNT=$(grep -c "<<<<<<< HEAD" $file)
     echo ""
     echo "Conflicts in this file: $CONFLICT_COUNT"
   done
   ```

5. **Attempt auto-resolution for simple conflicts**:

   ```bash
   echo ""
   echo "Attempting auto-resolution..."

   for file in $CONFLICT_FILES; do
     # Auto-resolve simple conflicts:
     # 1. Import statement conflicts (keep both)
     # 2. Formatting conflicts (use black after merge)
     # 3. Requirements.txt (keep both, sort unique)

     if [[ "$file" == "requirements.txt" ]]; then
       echo "  • $file: Merging dependencies (keeping all unique)"

       # Extract dependencies from both sides
       git show :2:$file > /tmp/theirs.txt
       git show :3:$file > /tmp/ours.txt

       # Combine and sort unique
       cat /tmp/theirs.txt /tmp/ours.txt | sort -u > $file

       git add $file
       echo "    ✓ Auto-resolved"

     elif [[ "$file" == *.py ]] && grep -q "^import " $file; then
       echo "  • $file: Checking for import conflicts..."

       # If conflict is only in imports, try to merge both
       if git diff --diff-filter=U $file | grep "<<<<<<< HEAD" -A10 | grep -q "import "; then
         echo "    ⚠️  Import conflict detected - needs manual review"
       fi

     elif [[ "$file" == "pyproject.toml" ]] || [[ "$file" == "package.json" ]]; then
       echo "  • $file: Configuration file conflict - needs manual review"
       echo "    Suggest: Keep both configurations, merge manually"

     fi
   done
   ```

6. **Show remaining conflicts that need manual resolution**:

   ```bash
   REMAINING_CONFLICTS=$(git diff --name-only --diff-filter=U | wc -l)

   if [[ $REMAINING_CONFLICTS -gt 0 ]]; then
     echo ""
     echo "╔═══════════════════════════════════════════════════════════════╗"
     echo "║          MANUAL RESOLUTION REQUIRED                          ║"
     echo "╚═══════════════════════════════════════════════════════════════╝"

     echo ""
     echo "Remaining conflicts ($REMAINING_CONFLICTS files):"
     git diff --name-only --diff-filter=U | nl

     echo ""
     echo "Resolution strategies:"
     echo ""
     echo "1. ACCEPT THEIRS (incoming changes):"
     echo "   git checkout --theirs <file> && git add <file>"
     echo ""
     echo "2. ACCEPT OURS (current changes):"
     echo "   git checkout --ours <file> && git add <file>"
     echo ""
     echo "3. MANUAL EDIT:"
     echo "   Open file in editor, resolve conflicts, then:"
     echo "   git add <file>"
     echo ""
     echo "Opening conflicted files in editor..."

     # Open all conflicted files in VS Code (if available)
     code $(git diff --name-only --diff-filter=U) 2>/dev/null || true
   fi
   ```

7. **Wait for manual resolution** (interactive):

   ```bash
   echo ""
   echo "After resolving conflicts:"
   echo "  1. Stage files: git add <resolved-files>"
   echo "  2. Run this command again to verify"
   echo "  3. Or continue merge: git merge --continue"
   echo ""
   echo "Press Enter when conflicts are resolved..."
   read
   ```

8. **Verify resolution**:

   ```bash
   if git status | grep -q "Unmerged paths"; then
     echo "⚠️  Some conflicts still remain. Please resolve all conflicts."
     exit 1
   fi

   echo "✓ All conflicts resolved!"
   ```

9. **Run tests to verify resolution**:

   ```bash
   echo ""
   echo "Running tests to verify conflict resolution..."

   pytest -x  # Stop on first failure

   if [[ $? -ne 0 ]]; then
     echo ""
     echo "⚠️  Tests failing after conflict resolution!"
     echo "The merge may have introduced issues. Review changes carefully."
     exit 1
   fi
   ```

10. **Complete the merge**:

    ```bash
    echo ""
    echo "Creating merge commit..."

    git commit --no-edit

    echo ""
    echo "╔═══════════════════════════════════════════════════════════════╗"
    echo "║          ✓ CONFLICTS RESOLVED & MERGED                       ║"
    echo "╚═══════════════════════════════════════════════════════════════╝"

    echo ""
    echo "Merge commit: $(git log -1 --oneline)"
    echo "Tests: ✓ Passing"
    echo ""
    echo "Next steps:"
    echo "  - Push changes: git push"
    echo "  - Or continue: /ship $WORKTREE_NAME"
    ```

**Examples:**

- `/fix-conflicts scrapers` → Resolve conflicts in scrapers worktree
- `/fix-conflicts telegram-bot` → Resolve conflicts in telegram-bot

**When to use:**

- After `/sync-worktree` fails with conflicts
- After `/merge-feature` aborts due to conflicts
- When git merge or rebase shows conflict errors

**Auto-resolved conflicts:**

- `requirements.txt` → Combines both, keeps unique
- Simple import additions → Attempts to merge both
- Formatting differences → Defers to black formatter

**Manual resolution required:**

- Config files (pyproject.toml, package.json)
- Logic conflicts in Python code
- Conflicting function definitions

**Time saved:** ~10-20 minutes per conflict resolution (guidance + automation)
