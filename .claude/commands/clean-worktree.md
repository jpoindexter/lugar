Safely clean up a completed worktree and its associated branches.

Parse $ARGUMENTS:

- Worktree name (required)
- `--force` flag (optional) - Delete even if not merged to main

Steps:

1. **Validate worktree exists**:

   ```bash
   if [[ ! -d ".trees/$WORKTREE_NAME" ]]; then
     echo "Error: Worktree '$WORKTREE_NAME' not found"
     echo ""
     echo "Available worktrees:"
     git worktree list
     exit 1
   fi

   BRANCH_NAME="feature/$WORKTREE_NAME"
   ```

2. **Check if feature is merged to main**:

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║          WORKTREE CLEANUP: $WORKTREE_NAME                     ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   echo ""
   echo "Checking merge status..."

   git fetch origin main --quiet

   # Check if branch is merged into main
   MERGE_BASE=$(git merge-base $BRANCH_NAME origin/main)
   BRANCH_HEAD=$(git rev-parse $BRANCH_NAME)

   if git merge-base --is-ancestor $BRANCH_HEAD origin/main 2>/dev/null; then
     echo "  ✓ Feature branch fully merged into main"
     SAFE_TO_DELETE=true
   else
     echo "  ⚠️  Feature branch NOT merged into main!"
     echo ""
     echo "  Commits not in main:"
     git log origin/main..$BRANCH_NAME --oneline | head -5

     if [[ "$FORCE_FLAG" != "true" ]]; then
       echo ""
       echo "  This worktree has unmerged changes."
       echo "  To delete anyway, use: /clean-worktree $WORKTREE_NAME --force"
       echo ""
       echo "  Or merge first: /merge-feature $WORKTREE_NAME"
       exit 1
     else
       echo ""
       echo "  ⚠️  --force flag detected. Proceeding with deletion..."
       SAFE_TO_DELETE=true
     fi
   fi
   ```

3. **Stash uncommitted changes** (backup):

   ```bash
   cd .trees/$WORKTREE_NAME

   if git status --porcelain | grep -q .; then
     echo ""
     echo "⚠️  Uncommitted changes detected!"
     git status --short

     echo ""
     echo "Creating backup stash..."
     git stash push -m "Backup before worktree cleanup - $(date)"

     STASH_REF=$(git rev-parse stash@{0})
     echo "  ✓ Changes stashed: $STASH_REF"
     echo "  Recover with: git stash apply $STASH_REF"
   fi

   cd /Users/jasonpoindexter/Documents/GitHub/lugar
   ```

4. **Remove worktree directory**:

   ```bash
   echo ""
   echo "Removing worktree directory..."

   git worktree remove .trees/$WORKTREE_NAME 2>/dev/null || \
   git worktree remove .trees/$WORKTREE_NAME --force

   if [[ $? -eq 0 ]]; then
     echo "  ✓ Worktree removed: .trees/$WORKTREE_NAME"
   else
     echo "  ✗ Failed to remove worktree"
     exit 1
   fi
   ```

5. **Delete local feature branch**:

   ```bash
   echo ""
   echo "Deleting local branch..."

   if git branch --list | grep -q "$BRANCH_NAME"; then
     git branch -d $BRANCH_NAME 2>/dev/null || git branch -D $BRANCH_NAME

     if [[ $? -eq 0 ]]; then
       echo "  ✓ Local branch deleted: $BRANCH_NAME"
     else
       echo "  ⚠️  Could not delete local branch"
     fi
   else
     echo "  • Local branch already removed"
   fi
   ```

6. **Prompt to delete remote branch**:

   ```bash
   echo ""
   echo "Delete remote branch on origin? (y/N)"
   read -r DELETE_REMOTE

   if [[ "$DELETE_REMOTE" == "y" ]] || [[ "$DELETE_REMOTE" == "Y" ]]; then
     echo "Deleting remote branch..."

     git push origin --delete $BRANCH_NAME 2>/dev/null

     if [[ $? -eq 0 ]]; then
       echo "  ✓ Remote branch deleted: origin/$BRANCH_NAME"
     else
       echo "  ⚠️  Remote branch may not exist or already deleted"
     fi
   else
     echo "  • Remote branch kept: origin/$BRANCH_NAME"
   fi
   ```

7. **Prune worktree references**:

   ```bash
   echo ""
   echo "Pruning worktree references..."

   git worktree prune

   echo "  ✓ Worktree references pruned"
   ```

8. **Display cleanup summary**:

   ```bash
   echo ""
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║          ✓ WORKTREE CLEANED UP                                ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   echo ""
   echo "Cleanup Summary:"
   echo "─────────────────────────────────────────────────────────────────"
   echo "  Worktree: $WORKTREE_NAME"
   echo "  Directory removed: .trees/$WORKTREE_NAME"
   echo "  Local branch: $([ -n "$(git branch --list $BRANCH_NAME)" ] && echo "kept" || echo "deleted")"
   echo "  Remote branch: $([ "$DELETE_REMOTE" == "y" ] && echo "deleted" || echo "kept")"

   if [[ -n "$STASH_REF" ]]; then
     echo ""
     echo "⚠️  Uncommitted changes backed up to stash: $STASH_REF"
     echo "   Recover: git stash apply $STASH_REF"
   fi

   echo ""
   echo "Remaining worktrees:"
   git worktree list
   ```

**Examples:**

- `/clean-worktree scrapers` → Clean up scrapers worktree (only if merged)
- `/clean-worktree notifications --force` → Force delete even if not merged

**When to use:**

- After feature is merged to main
- Abandoning a feature (with --force)
- Cleaning up old experimental branches
- Freeing up disk space

**Safety features:**

- Checks if merged to main before deleting
- Stashes uncommitted changes (backup)
- Requires --force for unmerged branches
- Prompts before deleting remote branch
- Shows recovery instructions if needed

**What gets deleted:**

1. Worktree directory (.trees/[name])
2. Local feature branch (feature/[name])
3. Optional: Remote branch (origin/feature/[name])

**What gets preserved:**

- Uncommitted changes (stashed with recovery instructions)
- Merged commits (already in main)

**Time saved:** ~4-6 minutes per cleanup (vs manual steps)
