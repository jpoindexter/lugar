Comprehensive health check for a worktree before starting work.

Parse $ARGUMENTS for worktree name (optional - auto-detect from pwd).

Steps:

1. **Determine worktree**:

   ```bash
   if [[ -n "$WORKTREE_NAME" ]]; then
     cd .trees/$WORKTREE_NAME
   fi

   # Auto-detect from current directory
   CURRENT_DIR=$(basename $(pwd))
   ```

2. **Run health checks**:

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║            WORKTREE HEALTH CHECK: $WORKTREE_NAME              ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"
   echo ""
   ```

3. **Check 1: Branch status**:

   ```bash
   echo "[1/7] Checking branch status..."

   BRANCH=$(git branch --show-current)
   echo "  Current branch: $BRANCH"

   # Check if up-to-date with remote
   git fetch origin $BRANCH --quiet 2>/dev/null

   LOCAL=$(git rev-parse @)
   REMOTE=$(git rev-parse @{u} 2>/dev/null)
   BASE=$(git merge-base @ @{u} 2>/dev/null)

   if [ "$LOCAL" = "$REMOTE" ]; then
     echo "  ✓ Up-to-date with remote"
   elif [ "$LOCAL" = "$BASE" ]; then
     echo "  ⚠️  Behind remote (need to pull)"
     NEEDS_PULL=true
   elif [ "$REMOTE" = "$BASE" ]; then
     echo "  ⚠️  Ahead of remote (need to push)"
     NEEDS_PUSH=true
   else
     echo "  ⚠️  Diverged from remote"
     NEEDS_SYNC=true
   fi
   ```

4. **Check 2: Uncommitted changes**:

   ```bash
   echo ""
   echo "[2/7] Checking for uncommitted changes..."

   CHANGES=$(git status --porcelain | wc -l | tr -d ' ')

   if [[ $CHANGES -eq 0 ]]; then
     echo "  ✓ No uncommitted changes"
   else
     echo "  ⚠️  $CHANGES uncommitted changes found:"
     git status --short | head -5
     if [[ $CHANGES -gt 5 ]]; then
       echo "  ... and $((CHANGES - 5)) more"
     fi
     HAS_CHANGES=true
   fi
   ```

5. **Check 3: Test suite**:

   ```bash
   echo ""
   echo "[3/7] Running test suite..."

   # Determine tests based on worktree
   if [[ "$WORKTREE_NAME" == "scrapers" ]]; then
     TEST_PATH="tests/test_scrapers.py"
   elif [[ "$WORKTREE_NAME" == "ai-agents" ]]; then
     TEST_PATH="tests/test_ai.py"
   elif [[ "$WORKTREE_NAME" == "telegram-bot" ]]; then
     TEST_PATH="tests/test_telegram.py"
   else
     TEST_PATH="tests/"
   fi

   pytest $TEST_PATH -q --tb=no 2>&1 | tail -1

   if [[ $? -eq 0 ]]; then
     echo "  ✓ All tests passing"
   else
     echo "  ✗ Tests failing"
     TESTS_FAILING=true
   fi
   ```

6. **Check 4: Dependencies**:

   ```bash
   echo ""
   echo "[4/7] Checking dependencies..."

   # Check if requirements.txt matches installed packages
   pip list --format=freeze > /tmp/installed.txt
   diff requirements.txt /tmp/installed.txt > /dev/null 2>&1

   if [[ $? -eq 0 ]]; then
     echo "  ✓ Dependencies up-to-date"
   else
     echo "  ⚠️  Dependencies may be out of sync"
     echo "     Run: pip install -r requirements.txt"
     NEEDS_INSTALL=true
   fi
   ```

7. **Check 5: Environment variables**:

   ```bash
   echo ""
   echo "[5/7] Checking environment configuration..."

   if [[ -f .env ]]; then
     echo "  ✓ .env file exists"

     # Check required variables
     REQUIRED_VARS=("DATABASE_URL" "TELEGRAM_BOT_TOKEN" "TELEGRAM_CHAT_ID")
     MISSING_VARS=()

     for var in "${REQUIRED_VARS[@]}"; do
       if ! grep -q "^$var=" .env; then
         MISSING_VARS+=("$var")
       fi
     done

     if [[ ${#MISSING_VARS[@]} -eq 0 ]]; then
       echo "  ✓ All required variables set"
     else
       echo "  ⚠️  Missing variables: ${MISSING_VARS[*]}"
       ENV_INCOMPLETE=true
     fi
   else
     echo "  ✗ .env file not found"
     echo "     Run: cp .env.example .env"
     NO_ENV=true
   fi
   ```

8. **Check 6: Docker services**:

   ```bash
   echo ""
   echo "[6/7] Checking Docker services..."

   docker-compose ps -q postgres > /dev/null 2>&1

   if [[ $? -eq 0 ]]; then
     # Check if postgres is actually running
     if docker-compose exec postgres pg_isready -U postgres > /dev/null 2>&1; then
       echo "  ✓ PostgreSQL running and ready"
     else
       echo "  ⚠️  PostgreSQL container exists but not ready"
       DB_NOT_READY=true
     fi
   else
     echo "  ⚠️  Docker services not running"
     echo "     Run: /dev-up"
     DOCKER_DOWN=true
   fi
   ```

9. **Check 7: Sync with main**:

   ```bash
   echo ""
   echo "[7/7] Checking sync with main branch..."

   git fetch origin main --quiet 2>/dev/null

   AHEAD=$(git rev-list --count main..HEAD)
   BEHIND=$(git rev-list --count HEAD..main)

   echo "  Commits ahead of main: $AHEAD"
   echo "  Commits behind main: $BEHIND"

   if [[ $BEHIND -gt 0 ]]; then
     echo "  ⚠️  Behind main - consider syncing"
     BEHIND_MAIN=true
   else
     echo "  ✓ Up-to-date with main"
   fi
   ```

10. **Display health report summary**:

    ```bash
    echo ""
    echo "╔═══════════════════════════════════════════════════════════════╗"
    echo "║                    HEALTH REPORT                              ║"
    echo "╚═══════════════════════════════════════════════════════════════╝"

    ISSUES=0

    if [[ "$NEEDS_PULL" == "true" ]]; then
      echo "⚠️  Branch behind remote → Run: git pull"
      ((ISSUES++))
    fi

    if [[ "$NEEDS_PUSH" == "true" ]]; then
      echo "⚠️  Unpushed commits → Run: git push"
      ((ISSUES++))
    fi

    if [[ "$HAS_CHANGES" == "true" ]]; then
      echo "⚠️  Uncommitted changes → Run: /test-worktree && /commit-lugar"
      ((ISSUES++))
    fi

    if [[ "$TESTS_FAILING" == "true" ]]; then
      echo "✗ Tests failing → Run: /test-pattern <scope> to debug"
      ((ISSUES++))
    fi

    if [[ "$NEEDS_INSTALL" == "true" ]]; then
      echo "⚠️  Dependencies out of sync → Run: pip install -r requirements.txt"
      ((ISSUES++))
    fi

    if [[ "$ENV_INCOMPLETE" == "true" ]] || [[ "$NO_ENV" == "true" ]]; then
      echo "✗ Environment not configured → Edit .env file"
      ((ISSUES++))
    fi

    if [[ "$DOCKER_DOWN" == "true" ]] || [[ "$DB_NOT_READY" == "true" ]]; then
      echo "⚠️  Docker services not running → Run: /dev-up"
      ((ISSUES++))
    fi

    if [[ "$BEHIND_MAIN" == "true" ]]; then
      echo "⚠️  Behind main → Run: /sync-worktree $WORKTREE_NAME"
      ((ISSUES++))
    fi

    echo ""
    if [[ $ISSUES -eq 0 ]]; then
      echo "✅ Worktree is healthy and ready for development!"
    else
      echo "Found $ISSUES issue(s) that should be addressed."
    fi
    ```

**Examples:**

- `/worktree-health` → Check current worktree
- `/worktree-health scrapers` → Check scrapers worktree

**When to use:**

- Start of day before beginning work
- After long break from a worktree
- Before creating a PR
- When things "feel broken"
- After pulling changes

**Checks performed:**

1. Branch sync status (ahead/behind remote)
2. Uncommitted changes
3. Test suite passing
4. Dependencies installed
5. Environment variables configured
6. Docker services running
7. Sync with main branch

**Time saved:** ~6-10 minutes (automated validation vs manual checks)
