# Parallel Development with Git Worktrees & Claude Code

This guide explains how to develop multiple features simultaneously using Git worktrees and custom Claude Code slash commands, without conflicts or stepping on each other's toes.

## Table of Contents

1. [What Are Git Worktrees?](#what-are-git-worktrees)
2. [Current Worktree Setup](#current-worktree-setup)
3. [Custom Slash Commands](#custom-slash-commands)
4. [Step-by-Step Workflow](#step-by-step-workflow)
5. [Merge Strategy](#merge-strategy)
6. [Troubleshooting](#troubleshooting)

---

## What Are Git Worktrees?

**Git worktrees** allow you to have multiple working directories from the same repository, each on a different branch, all in separate physical directories.

### Why Use Worktrees for Lugar?

**Problem:**

- Opening multiple Claude Code sessions in the same directory causes file conflicts
- Working on scrapers, AI agents, and Telegram bot simultaneously overwrites changes
- Hard to context-switch between features

**Solution:**

- Each worktree is a separate directory on its own branch
- Open independent Claude Code sessions in each worktree
- Develop features in complete isolation
- Merge back to main when ready

### Benefits

✅ **No conflicts** - Each session modifies different physical files
✅ **True parallelism** - Work on 4 features simultaneously
✅ **Independent testing** - Test each feature without affecting others
✅ **Easy context switching** - Just open different terminal windows
✅ **Clean merge workflow** - Merge features sequentially with full control

---

## Current Worktree Setup

Your Lugar repository has **4 pre-configured worktrees** for parallel development:

```
lugar/                              [main branch]
├── .trees/
│   ├── database/                   [feature/database-models]
│   ├── scrapers/                   [feature/scrapers]
│   ├── ai-agents/                  [feature/ai-agents]
│   └── telegram-bot/               [feature/telegram-bot]
├── .claude/
│   └── commands/                   [6 custom slash commands]
├── src/
├── docs/
└── ...
```

### Worktree Breakdown

| Worktree | Branch | Purpose | Files to Create |
|----------|--------|---------|-----------------|
| **database** | `feature/database-models` | Foundation: DB models & config | `src/database.py`, `src/config.py`, `migrations/*.py` |
| **scrapers** | `feature/scrapers` | Web scraping for Idealista & Fotocasa | `src/scrapers/base.py`, `src/scrapers/idealista.py`, `src/scrapers/fotocasa.py`, `src/scrapers/manager.py` |
| **ai-agents** | `feature/ai-agents` | AI filtering & analysis | `src/ai/filter.py`, `src/ai/analyzer.py` |
| **telegram-bot** | `feature/telegram-bot` | Telegram notifications & commands | `src/telegram/bot.py`, `src/telegram/commands.py`, `src/telegram/notifier.py`, `src/scheduler.py` |

### View Your Worktrees

```bash
# From main repository
git worktree list

# Output:
# /Users/.../lugar                    ceca0c0 [main]
# /Users/.../lugar/.trees/database    ceca0c0 [feature/database-models]
# /Users/.../lugar/.trees/scrapers    ceca0c0 [feature/scrapers]
# /Users/.../lugar/.trees/ai-agents   ceca0c0 [feature/ai-agents]
# /Users/.../lugar/.trees/telegram-bot ceca0c0 [feature/telegram-bot]
```

---

## Custom Slash Commands

You have **21 custom slash commands** available in all Claude Code sessions, organized into 3 tiers:

- **Tier 1 (4 commands):** Daily Docker operations - used 20-40× per week
- **Tier 2 (6 commands):** High-value workflows - used 15-25× per week
- **Tier 3 (5 commands):** Advanced features - used 5-10× per week
- **Feature-Specific (6 commands):** Scraping, AI, DB, testing - used as needed

**Total time saved: ~450 minutes/week (7.5 hours)**

---

## Tier 1: Daily Docker Operations

### `/dev-up` - Start Development Environment

Start all Docker services with health checks.

```bash
/dev-up                  # Start core services
/dev-up --profile api    # Include API server
/dev-up --build          # Rebuild before starting
```

**What it does:** `docker-compose up -d` + health checks + service URLs

**Use when:** Starting work, after system restart

---

### `/dev-down` - Stop Development Environment

Stop Docker services with optional data cleanup.

```bash
/dev-down           # Stop, keep data
/dev-down --clean   # Stop, delete all data
```

**What it does:** `docker-compose down` with optional `-v` flag

**Use when:** End of day, switching projects, cleaning up

---

### `/logs [service]` - View Service Logs

View logs from Docker services with follow mode.

```bash
/logs                    # All services
/logs telegram-bot       # Telegram bot only
/logs scraper-worker     # Scraper only
/logs --tail 50         # Last 50 lines
```

**What it does:** `docker-compose logs -f [service]`

**Use when:** Debugging, monitoring, checking errors

---

### `/rebuild` - Rebuild & Restart Services

Rebuild Docker images after code changes.

```bash
/rebuild
```

**What it does:** `docker-compose up -d --build` + health checks

**Use when:** After modifying Python code, Dockerfile, or requirements.txt

---

## Tier 2: High-Value Workflows

### `/ship [worktree]` ⭐ Most Powerful Command

Complete feature delivery: format → test → commit → push → create PR.

```bash
/ship scrapers      # Ship scrapers feature
/ship               # Auto-detect from current directory
```

**What it automates:**

1. Format code with black
2. Run relevant tests
3. Stage all changes
4. Create conventional commit (auto-detect scope)
5. Push to remote with `-u` flag
6. Create GitHub PR with auto-generated summary
7. Display PR URL

**Time saved:** 8-12 minutes per feature delivery

**Use when:** Feature ready for review, tests passing

---

### `/sync-worktree [worktree] [--rebase]`

Update worktree branch with latest changes from main.

```bash
/sync-worktree scrapers           # Merge main into scrapers
/sync-worktree ai-agents --rebase # Rebase ai-agents onto main
```

**What it automates:**

1. Stash uncommitted changes
2. Fetch origin main
3. Merge or rebase
4. Handle conflicts (guidance if needed)
5. Pop stash
6. Run quick tests

**Time saved:** 5-8 minutes per sync

**Use when:** Daily sync, before PRs, after features merge to main

---

### `/status-all`

Cross-worktree dashboard showing all development status.

```bash
/status-all
```

**What it shows:**

- Table with all worktrees (branch, changes, ahead/behind, last commit)
- Highlights worktrees needing attention
- Suggests next actions

**Time saved:** 5-7 minutes vs checking each worktree manually

**Use when:** Start of day, before creating PRs, context switching

---

### `/test-worktree [worktree] [--coverage]`

Pre-commit quality checks: format → lint → type check → test.

```bash
/test-worktree              # Full quality check
/test-worktree scrapers     # Test scrapers worktree
/test-worktree --coverage   # Include coverage report
/test-worktree --quick      # Skip type checking
```

**What it automates:**

1. Format code (black)
2. Type check (mypy)
3. Lint (flake8)
4. Run tests (pytest)
5. Show coverage if requested

**Time saved:** 3-4 minutes per test run

**Use when:** Before every commit, before `/ship`

---

### `/merge-feature [worktree]`

Safely merge feature branch to main with validation.

```bash
/merge-feature scrapers     # Merge scrapers to main
/merge-feature database     # Merge database to main
```

**What it automates:**

1. Verify PR approved (gh CLI)
2. Switch to main, pull latest
3. Merge feature branch (--no-ff)
4. Run full test suite
5. Push to main if tests pass
6. Optionally delete remote branch

**Time saved:** 6-10 minutes per merge

**Use when:** PR approved, ready to integrate to main

---

### `/quick-commit [message]`

Fast commit & push for small changes (skip PR).

```bash
/quick-commit update readme           # docs: update readme
/quick-commit fix typo in config      # config: fix typo in config
/quick-commit feat(scraper): add rate limiting  # Use provided format
```

**What it automates:**

1. Format with black
2. Quick lint check
3. Stage all changes
4. Create conventional commit
5. Push to current branch

**Time saved:** 3-4 minutes per small commit

**Use when:** Docs, config tweaks, minor fixes (not features)

---

## Tier 3: Advanced Features

### `/fix-conflicts [worktree]`

Smart merge conflict resolution with automated fixes.

```bash
/fix-conflicts scrapers        # Resolve conflicts in scrapers
/fix-conflicts telegram-bot    # Resolve conflicts in telegram-bot
```

**What it automates:**

1. Identify conflicting files
2. Auto-resolve `requirements.txt` (merge both, keep unique)
3. Guide manual resolution for complex conflicts
4. Run tests after resolution
5. Create merge commit

**Time saved:** 10-20 minutes per conflict resolution

**Use when:** After `/sync-worktree` fails, merge conflicts occur

---

### `/worktree-health [worktree]`

7-point health check for worktree before starting work.

```bash
/worktree-health scrapers      # Check scrapers health
/worktree-health               # Check current worktree
```

**Health checks:**

1. Branch sync status (ahead/behind remote)
2. Uncommitted changes
3. Test suite passing
4. Dependencies installed
5. Environment variables configured
6. Docker services running
7. Sync with main branch

**Time saved:** 6-10 minutes vs manual checks

**Use when:** Start of day, after long break, when things "feel broken"

---

### `/create-worktree [name] [base-branch]`

Automated worktree setup with dependencies and tests.

```bash
/create-worktree notifications              # Create from main
/create-worktree web-dashboard main        # Explicit base
/create-worktree hotfix-scraper feature/scrapers  # Branch from feature
```

**What it automates:**

1. Create feature branch from base
2. Create worktree directory
3. Copy .env configuration
4. Install dependencies (venv + pip install)
5. Run initial tests
6. Create initial commit with `.worktree-info`
7. Push branch to remote
8. Display success with `cd` command

**Time saved:** 8-12 minutes per worktree setup

**Use when:** Starting new parallel feature, experimental branches

---

### `/clean-worktree [worktree] [--force]`

Safe worktree cleanup with merge validation.

```bash
/clean-worktree scrapers              # Clean up (only if merged)
/clean-worktree notifications --force # Force delete even if not merged
```

**What it automates:**

1. Verify feature merged to main
2. Stash uncommitted changes (backup)
3. Remove worktree directory
4. Delete local + remote branches
5. Prune worktree references
6. Display cleanup summary

**Time saved:** 4-6 minutes per cleanup

**Use when:** After feature merged, abandoning feature, freeing disk space

---

### `/pre-commit-check`

Complete pre-commit quality suite with coverage gates.

```bash
/pre-commit-check
```

**What it automates:**

1. Format code (black)
2. Lint (flake8)
3. Type check (mypy)
4. Test suite (pytest + coverage)
5. Check 80% coverage threshold
6. Combined report with pass/fail

**Time saved:** 5 minutes vs running separately

**Use when:** Before important commits, before PRs, after refactoring

---

## Feature-Specific Commands

### `/new-scraper <name>`

Scaffold complete scraper with tests and config.

```bash
/new-scraper fotocasa
```

**Creates:** Scraper class, tests, config entry, manager registration

---

### `/test-ai <filter|analyze> [listing_id]`

Interactive AI agent testing with real or mock data.

```bash
/test-ai filter          # Test with mock data
/test-ai filter 123      # Test with listing ID 123
/test-ai analyze 456     # Test analyzer on listing 456
```

**Shows:** Score, reasoning, token usage, cost estimate

---

### `/migrate <up|create|down|status|history>`

Database migration management with safety checks.

```bash
/migrate status                      # Current version
/migrate create add_photos_field     # Generate migration
/migrate up                          # Apply migrations
```

**Features:** Alembic wrapper, safety checks, change preview

---

### `/scrape-test <source> [flags]`

Manual scraper testing with debugging output.

```bash
/scrape-test idealista --verbose --limit 5
/scrape-test all --save
```

**Shows:** Parsed listings, errors, performance metrics

---

### `/test-pattern <scope>`

Smart test runner for different scopes.

```bash
/test-pattern scrapers    # Scraper tests
/test-pattern coverage    # With coverage report
/test-pattern all         # Full suite
```

**Features:** Auto-detects pytest command, shows coverage

---

### `/commit-lugar <message>`

Conventional commits with auto-detected scope.

```bash
/commit-lugar add fotocasa scraper    # feat(scraper): add fotocasa scraper
```

**Features:** Scope detection, type inference, Claude Code attribution

---

## Step-by-Step Workflow

Follow these steps to develop features in parallel using worktrees.

### Phase 1: Database Foundation (Days 1-3)

**Goal:** Create the foundational database models and configuration system.

**Who:** 1 developer (or 1 Claude Code session)

**Steps:**

```bash
# 1. Navigate to database worktree
cd .trees/database

# 2. Open Claude Code in this directory
# Start a new Claude Code session here

# 3. Create database models
# Prompt: "Create src/database.py with SQLAlchemy models for Listing, ScrapingRun, and UserPreference based on docs/02-architecture/02-data-models.md"

# 4. Create config loader
# Prompt: "Create src/config.py to load environment variables and JSON configs from config/"

# 5. Create initial migration
/migrate create initial_schema

# 6. Run tests
/test-pattern all

# 7. Commit changes
/commit-lugar implement database models and config system

# 8. Push branch
git push -u origin feature/database-models

# 9. Create PR (optional - or wait to merge locally)
gh pr create --title "Database models and config system" --base main
```

**Deliverables:**

- ✅ `src/database.py` - Listing, ScrapingRun models
- ✅ `src/config.py` - Config loading from .env and JSON
- ✅ `migrations/versions/*.py` - Initial database schema
- ✅ Tests for models and config

**⚠️ IMPORTANT:** This must be completed and merged to main before starting Phase 2!

---

### Phase 2: Parallel Development (Days 3-8)

Once database is merged to main, start 3 parallel development tracks.

#### Track A: Scrapers (2 developers or 2 Claude Code sessions)

```bash
# Developer 1: Idealista Scraper
cd .trees/scrapers

# Update from main (includes database models)
git merge main

# Create Idealista scraper
/new-scraper idealista

# Test the scraper
/scrape-test idealista --verbose --limit 3

# Run tests
/test-pattern scrapers

# Commit
/commit-lugar implement idealista scraper with price/size/location parsing

# Push
git push -u origin feature/scrapers
```

```bash
# Developer 2: Fotocasa Scraper (in same worktree or separate session)
# Same steps as above but for Fotocasa
/new-scraper fotocasa
/scrape-test fotocasa --verbose --limit 3
/test-pattern scrapers
/commit-lugar implement fotocasa scraper
```

**Deliverables:**

- ✅ `src/scrapers/base.py` - BaseScraper interface
- ✅ `src/scrapers/idealista.py` - Idealista scraper
- ✅ `src/scrapers/fotocasa.py` - Fotocasa scraper
- ✅ `src/scrapers/manager.py` - ScraperManager orchestration
- ✅ Tests for all scrapers

---

#### Track B: AI Agents (1 developer)

```bash
# Navigate to AI worktree
cd .trees/ai-agents

# Update from main (includes database models)
git merge main

# Create FilterAgent
# Prompt: "Create src/ai/filter.py with FilterAgent class that scores listings using Claude Haiku API based on criteria from config/preferences.json"

# Test the agent
/test-ai filter

# Create AnalyzeAgent (optional for MVP)
# Prompt: "Create src/ai/analyzer.py with AnalyzeAgent class for red flags and pricing analysis"

/test-ai analyze

# Run tests
/test-pattern ai

# Commit
/commit-lugar implement AI filtering agent with Claude Haiku integration

# Push
git push -u origin feature/ai-agents
```

**Deliverables:**

- ✅ `src/ai/filter.py` - FilterAgent with scoring logic
- ✅ `src/ai/analyzer.py` - AnalyzerAgent (optional)
- ✅ Prompt templates for Claude API
- ✅ Tests with mocked API responses

---

#### Track C: Telegram Bot (1-2 developers)

```bash
# Navigate to Telegram worktree
cd .trees/telegram-bot

# Update from main (includes database models + AI agents)
git merge main
git merge feature/ai-agents  # Get AI agents for notifications

# Create Telegram bot
# Prompt: "Create src/telegram/bot.py with python-telegram-bot long-polling bot that handles /start, /status, /pause, /resume commands"

# Create notifier
# Prompt: "Create src/telegram/notifier.py to send rich notifications to Telegram when new high-scoring listings are found"

# Create scheduler
# Prompt: "Create src/scheduler.py with APScheduler to run scrapers every 15 minutes, filter new listings, and send notifications"

# Test commands locally
# Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env
# python -m src.telegram.bot

# Run tests
/test-pattern telegram

# Commit
/commit-lugar implement telegram bot with notifications and commands

# Push
git push -u origin feature/telegram-bot
```

**Deliverables:**

- ✅ `src/telegram/bot.py` - Bot entry point
- ✅ `src/telegram/commands.py` - Command handlers
- ✅ `src/telegram/notifier.py` - Notification formatting
- ✅ `src/scheduler.py` - APScheduler orchestration
- ✅ Tests for bot commands

---

### Phase 3: Merge to Main (Days 8-9)

Once all features are complete, merge them back to main **sequentially**.

```bash
# Navigate to main repository
cd /Users/jasonpoindexter/Documents/GitHub/lugar

# Ensure main is clean
git status

# Step 1: Merge database (already done in Phase 1)
git checkout main
git merge feature/database-models
git push origin main

# Step 2: Merge scrapers
git merge feature/scrapers

# If conflicts occur:
# - Review conflict files
# - Manually resolve or ask Claude Code to resolve
# - git add <resolved-files>
# - git commit

git push origin main

# Step 3: Merge AI agents
git merge feature/ai-agents
# Resolve any conflicts
git push origin main

# Step 4: Merge Telegram bot
git merge feature/telegram-bot
# Resolve any conflicts
git push origin main

# Step 5: Run full test suite
/test-pattern coverage

# Step 6: Test end-to-end
docker-compose up -d
docker-compose logs -f

# Step 7: Clean up worktrees (optional - keep if needed for future work)
git worktree remove .trees/database
git worktree remove .trees/scrapers
git worktree remove .trees/ai-agents
git worktree remove .trees/telegram-bot

# Delete merged branches (optional)
git branch -d feature/database-models
git branch -d feature/scrapers
git branch -d feature/ai-agents
git branch -d feature/telegram-bot
```

---

### Phase 4: Integration Testing (Days 9-10)

```bash
# From main repository
cd /Users/jasonpoindexter/Documents/GitHub/lugar

# Run full integration test
docker-compose --build up -d

# Check all services
docker-compose ps

# Monitor logs
docker-compose logs -f scraper-worker
docker-compose logs -f telegram-bot

# Test Telegram bot
# Send /status to your bot in Telegram

# Test scraping manually
/scrape-test all --limit 5 --save

# Verify database
docker-compose exec postgres psql -U postgres lugar -c "SELECT COUNT(*) FROM listings;"

# Run full test suite
/test-pattern coverage

# Check coverage report
open htmlcov/index.html
```

---

## Merge Strategy

### Dependency Order

```
Phase 1:  Database & Config   [MUST MERGE FIRST]
          └─ Creates foundation

Phase 2:  Scrapers + AI       [CAN MERGE IN PARALLEL]
          ├─ Both depend on database
          └─ Independent of each other

Phase 3:  Telegram Bot        [MERGE LAST]
          └─ Depends on scrapers + AI + database
```

### Minimizing Conflicts

**Low-Risk Files (Independent):**

- `src/scrapers/idealista.py` ← Only scrapers team touches
- `src/scrapers/fotocasa.py` ← Only scrapers team touches
- `src/ai/filter.py` ← Only AI team touches
- `src/telegram/bot.py` ← Only Telegram team touches

**Potential Conflict Files:**

- `src/database.py` ← All teams reference, but only database team creates
- `src/scrapers/manager.py` ← Multiple scrapers might modify
- `requirements.txt` ← Teams might add different packages

**Conflict Resolution Strategy:**

1. **Merge foundation first** (database) to avoid conflicts
2. **Update feature branches** from main before merging:

   ```bash
   cd .trees/scrapers
   git merge main  # Pull in database changes
   ```

3. **Merge features sequentially** (not all at once)
4. **Use Claude Code to resolve conflicts**:

   ```
   Prompt: "Resolve merge conflicts in src/scrapers/manager.py - keep both SCRAPERS dictionary entries"
   ```

---

## Troubleshooting

### Issue: "fatal: '.trees/database' is already checked out"

**Cause:** Worktree already exists.

**Solution:**

```bash
# List existing worktrees
git worktree list

# Remove the worktree if needed
git worktree remove .trees/database

# Re-create it
git worktree add .trees/database -b feature/database-models
```

---

### Issue: "Changes not showing up in main branch"

**Cause:** Working in a worktree but expecting changes in main.

**Solution:**

- Worktrees are isolated
- Changes in `.trees/scrapers/` don't affect `main` until merged
- Commit in worktree, then merge to main:

  ```bash
  cd /Users/jasonpoindexter/Documents/GitHub/lugar
  git merge feature/scrapers
  ```

---

### Issue: "Custom slash command not showing up"

**Cause:** Commands are in `.claude/commands/` but not visible in Claude Code.

**Solution:**

```bash
# Restart Claude Code session
# Commands should appear in slash command menu

# Verify files exist
ls -la .claude/commands/

# If missing, they're in main branch but not in your worktree
cd .trees/scrapers
git merge main  # Pull in custom commands from main
```

---

### Issue: "Merge conflict in requirements.txt"

**Cause:** Multiple teams added different packages.

**Solution:**

```bash
# Accept both changes (union of dependencies)
# Manually edit requirements.txt to include all packages

# Or ask Claude Code:
# Prompt: "Resolve merge conflict in requirements.txt - keep all unique packages from both branches"

git add requirements.txt
git commit
```

---

### Issue: "Database models not found in scraper worktree"

**Cause:** Database feature not merged to main, or worktree not updated.

**Solution:**

```bash
# Option 1: Merge database to main first
cd /Users/jasonpoindexter/Documents/GitHub/lugar
git merge feature/database-models

# Then update scraper worktree
cd .trees/scrapers
git merge main

# Option 2: Merge database branch directly into scraper branch
cd .trees/scrapers
git merge feature/database-models
```

---

## Advanced Workflows

### Adding More Worktrees

```bash
# Create worktree for web dashboard (future)
git worktree add .trees/web-dashboard -b feature/web-dashboard

# Create worktree for testing
git worktree add .trees/testing -b test/comprehensive-suite
```

### Removing Worktrees

```bash
# Remove worktree when feature is complete
git worktree remove .trees/database

# Prune stale worktrees
git worktree prune

# Delete branch after merging
git branch -d feature/database-models
```

### Updating Worktrees from Main

```bash
# Pull latest main changes into your worktree
cd .trees/scrapers
git merge main

# Or rebase (cleaner history)
git rebase main
```

### Stashing Changes Between Worktrees

```bash
# In worktree A
git stash push -m "WIP: scraper refactor"

# Switch to worktree B
cd .trees/ai-agents

# Apply stash from worktree A (optional, usually not needed)
git stash list
git stash apply stash@{0}
```

---

## Quick Reference

### Common Commands

```bash
# View all worktrees
git worktree list

# Create new worktree
git worktree add <path> -b <branch-name>

# Remove worktree
git worktree remove <path>

# Merge feature to main
git checkout main
git merge <feature-branch>

# Update worktree from main
cd .trees/<worktree>
git merge main
```

### Worktree Locations

```bash
# Main repository
cd /Users/jasonpoindexter/Documents/GitHub/lugar

# Database worktree
cd /Users/jasonpoindexter/Documents/GitHub/lugar/.trees/database

# Scrapers worktree
cd /Users/jasonpoindexter/Documents/GitHub/lugar/.trees/scrapers

# AI agents worktree
cd /Users/jasonpoindexter/Documents/GitHub/lugar/.trees/ai-agents

# Telegram bot worktree
cd /Users/jasonpoindexter/Documents/GitHub/lugar/.trees/telegram-bot
```

### Custom Commands Quick Reference (All 21 Commands)

**Tier 1: Daily Docker Operations (4)**

| Command | Usage | Purpose | Saves |
|---------|-------|---------|-------|
| `/dev-up` | `/dev-up [--profile api]` | Start Docker environment | 2-3 min |
| `/dev-down` | `/dev-down [--clean]` | Stop Docker environment | 1-2 min |
| `/logs` | `/logs [service]` | View service logs | 1 min |
| `/rebuild` | `/rebuild` | Rebuild & restart services | 2-3 min |

**Tier 2: High-Value Workflows (6)**

| Command | Usage | Purpose | Saves |
|---------|-------|---------|-------|
| `/ship` ⭐ | `/ship [worktree]` | Complete feature delivery (format→test→commit→push→PR) | 8-12 min |
| `/sync-worktree` | `/sync-worktree [worktree] [--rebase]` | Update worktree from main | 5-8 min |
| `/status-all` | `/status-all` | Cross-worktree dashboard | 5-7 min |
| `/test-worktree` | `/test-worktree [worktree] [--coverage]` | Pre-commit quality checks | 3-4 min |
| `/merge-feature` | `/merge-feature [worktree]` | Safe merge to main with validation | 6-10 min |
| `/quick-commit` | `/quick-commit [message]` | Fast commit & push (skip PR) | 3-4 min |

**Tier 3: Advanced Features (5)**

| Command | Usage | Purpose | Saves |
|---------|-------|---------|-------|
| `/fix-conflicts` | `/fix-conflicts [worktree]` | Smart conflict resolution | 10-20 min |
| `/worktree-health` | `/worktree-health [worktree]` | 7-point health check | 6-10 min |
| `/create-worktree` | `/create-worktree [name] [base]` | Automated worktree setup | 8-12 min |
| `/clean-worktree` | `/clean-worktree [worktree] [--force]` | Safe cleanup with validation | 4-6 min |
| `/pre-commit-check` | `/pre-commit-check` | Complete quality suite (format→lint→type→test) | 5 min |

**Feature-Specific Commands (6)**

| Command | Usage | Purpose |
|---------|-------|---------|
| `/new-scraper` | `/new-scraper <name>` | Scaffold scraper with tests |
| `/test-ai` | `/test-ai <filter\|analyze> [id]` | Test AI agents interactively |
| `/migrate` | `/migrate <up\|create\|down\|status>` | Database migration management |
| `/scrape-test` | `/scrape-test <source> [flags]` | Manual scraper testing |
| `/test-pattern` | `/test-pattern <scope>` | Smart test runner |
| `/commit-lugar` | `/commit-lugar <message>` | Conventional commits with auto-scope |

**Total Weekly Time Savings: ~450 minutes (7.5 hours)**

---

## Next Steps

1. **Start with Database** (Phase 1):

   ```bash
   cd .trees/database
   # Open Claude Code
   # Prompt: "Create database models based on docs/02-architecture/02-data-models.md"
   ```

2. **Parallel Development** (Phase 2):
   - Open 3 Claude Code sessions simultaneously
   - Work on scrapers, AI, and Telegram in parallel
   - Use custom commands to accelerate development

3. **Merge and Test** (Phase 3):
   - Merge features sequentially to main
   - Run integration tests
   - Deploy to production

---

**Last Updated:** 2025-01-26
**Guide Version:** 1.0
**Author:** Claude Code + Jason Poindexter
