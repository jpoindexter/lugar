Create a new worktree for parallel feature development.

Parse $ARGUMENTS:

- Feature name (required) - Name of the new feature/worktree
- Base branch (optional) - Branch to create from (default: main)

Steps:

1. **Validate inputs**:

   ```bash
   if [[ -z "$FEATURE_NAME" ]]; then
     echo "Error: Feature name required"
     echo "Usage: /create-worktree <feature-name> [base-branch]"
     echo ""
     echo "Examples:"
     echo "  /create-worktree notifications"
     echo "  /create-worktree web-dashboard main"
     exit 1
   fi

   # Sanitize feature name (lowercase, hyphens only)
   FEATURE_NAME=$(echo "$FEATURE_NAME" | tr '[:upper:]' '[:lower:]' | tr '_' '-')
   BASE_BRANCH=${BASE_BRANCH:-main}
   ```

2. **Check if worktree already exists**:

   ```bash
   if [[ -d ".trees/$FEATURE_NAME" ]]; then
     echo "⚠️  Worktree '$FEATURE_NAME' already exists at .trees/$FEATURE_NAME"
     echo ""
     echo "Options:"
     echo "  - Use existing worktree: cd .trees/$FEATURE_NAME"
     echo "  - Delete and recreate: /clean-worktree $FEATURE_NAME --force && /create-worktree $FEATURE_NAME"
     exit 1
   fi
   ```

3. **Create feature branch**:

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║          CREATING NEW WORKTREE: $FEATURE_NAME                 ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   echo ""
   echo "Step 1/8: Creating feature branch..."

   # Ensure base branch is up-to-date
   git fetch origin $BASE_BRANCH
   git checkout $BASE_BRANCH
   git pull origin $BASE_BRANCH

   BRANCH_NAME="feature/$FEATURE_NAME"

   # Check if branch already exists
   if git show-ref --verify --quiet refs/heads/$BRANCH_NAME; then
     echo "  ⚠️  Branch '$BRANCH_NAME' already exists"
     echo "     Using existing branch"
   else
     echo "  Creating branch: $BRANCH_NAME from $BASE_BRANCH"
   fi
   ```

4. **Create worktree directory**:

   ```bash
   echo ""
   echo "Step 2/8: Creating worktree directory..."

   mkdir -p .trees

   git worktree add .trees/$FEATURE_NAME -b $BRANCH_NAME 2>/dev/null || \
   git worktree add .trees/$FEATURE_NAME $BRANCH_NAME

   echo "  ✓ Worktree created at .trees/$FEATURE_NAME"
   ```

5. **Copy environment configuration**:

   ```bash
   echo ""
   echo "Step 3/8: Copying environment configuration..."

   if [[ -f .env ]]; then
     cp .env .trees/$FEATURE_NAME/.env
     echo "  ✓ .env file copied"
   else
     echo "  ⚠️  No .env file found in main worktree"
     echo "     Copy .env.example manually: cp .env.example .trees/$FEATURE_NAME/.env"
   fi
   ```

6. **Install dependencies**:

   ```bash
   echo ""
   echo "Step 4/8: Installing dependencies..."

   cd .trees/$FEATURE_NAME

   # Check if venv exists, create if not
   if [[ ! -d "venv" ]]; then
     python3.11 -m venv venv
   fi

   source venv/bin/activate
   pip install -r requirements.txt --quiet

   echo "  ✓ Dependencies installed"
   ```

7. **Run initial tests**:

   ```bash
   echo ""
   echo "Step 5/8: Running initial tests..."

   pytest --collect-only -q > /dev/null 2>&1

   if [[ $? -eq 0 ]]; then
     echo "  ✓ Test collection successful"

     # Run actual tests
     pytest -x --tb=short -q

     if [[ $? -eq 0 ]]; then
       echo "  ✓ All tests passing"
     else
       echo "  ⚠️  Some tests failing (expected if base branch has issues)"
     fi
   else
     echo "  ⚠️  No tests found or test collection failed"
   fi
   ```

8. **Create initial commit**:

   ```bash
   echo ""
   echo "Step 6/8: Creating initial commit..."

   # Create a .worktree-info file documenting the worktree
   cat > .worktree-info <<EOF
   # Worktree Information
   Feature: $FEATURE_NAME
   Created: $(date)
   Base Branch: $BASE_BRANCH
   Purpose: [Add purpose here]

   ## Development Checklist
   - [ ] Implement feature
   - [ ] Write tests
   - [ ] Update documentation
   - [ ] Run /test-worktree
   - [ ] Create PR with /ship
   EOF

   git add .worktree-info
   git commit -m "docs: initialize $FEATURE_NAME worktree

   Created worktree for $FEATURE_NAME feature development.
   Base branch: $BASE_BRANCH

   🤖 Generated with [Claude Code](https://claude.com/claude-code)

   Co-Authored-By: Claude <noreply@anthropic.com>"

   echo "  ✓ Initial commit created"
   ```

9. **Push branch to remote**:

   ```bash
   echo ""
   echo "Step 7/8: Pushing to remote..."

   git push -u origin $BRANCH_NAME

   echo "  ✓ Branch pushed to origin"
   ```

10. **Display success summary**:

    ```bash
    cd /Users/jasonpoindexter/Documents/GitHub/lugar

    echo ""
    echo "╔═══════════════════════════════════════════════════════════════╗"
    echo "║          ✓ WORKTREE CREATED SUCCESSFULLY                      ║"
    echo "╚═══════════════════════════════════════════════════════════════╝"

    echo ""
    echo "Worktree Details:"
    echo "─────────────────────────────────────────────────────────────────"
    echo "  Name: $FEATURE_NAME"
    echo "  Path: .trees/$FEATURE_NAME"
    echo "  Branch: $BRANCH_NAME"
    echo "  Base: $BASE_BRANCH"
    echo ""
    echo "Start working:"
    echo "  cd .trees/$FEATURE_NAME"
    echo ""
    echo "Useful commands:"
    echo "  /worktree-health         - Check worktree health"
    echo "  /test-worktree           - Run tests"
    echo "  /sync-worktree $FEATURE_NAME - Sync with main"
    echo "  /ship $FEATURE_NAME      - Ship feature when ready"
    echo ""
    echo "Edit .worktree-info to document your feature purpose."
    ```

**Examples:**

- `/create-worktree notifications` → Create notifications feature worktree
- `/create-worktree web-dashboard main` → Create web-dashboard from main
- `/create-worktree hotfix-scraper feature/scrapers` → Branch from scrapers feature

**When to use:**

- Starting a new feature that can be developed in parallel
- Creating experimental branches
- Setting up hotfix workflows
- Adding team members to different features

**What gets created:**

1. New feature branch (feature/[name])
2. Worktree directory (.trees/[name])
3. Copied .env configuration
4. Installed dependencies (venv + pip install)
5. Initial commit with .worktree-info
6. Remote branch on origin

**Time saved:** ~8-12 minutes per worktree setup (vs manual steps)
