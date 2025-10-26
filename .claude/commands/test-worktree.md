Run pre-commit quality checks: format → lint → type check → test.

This is the comprehensive testing workflow you should run before committing.

Parse $ARGUMENTS:

- Worktree name (optional) - Auto-detect from pwd if omitted
- `--coverage` flag - Include coverage report
- `--quick` flag - Skip type checking and run only modified tests

Steps:

1. **Determine test scope** based on worktree:

   ```bash
   # If in scrapers worktree → run scraper tests
   # If in ai-agents → run AI tests
   # If in telegram-bot → run Telegram tests
   # If in main or database → run all tests
   ```

2. **Step 1: Format code with black**:

   ```bash
   echo "╔═══════════════════════════════════╗"
   echo "║  Step 1/4: Formatting Code      ║"
   echo "╚═══════════════════════════════════╝"

   black src/ tests/

   # Show what was reformatted
   git diff --name-only | grep -E '\.py$' | head -5
   ```

3. **Step 2: Type check with mypy** (unless --quick):

   ```bash
   echo "╔═══════════════════════════════════╗"
   echo "║  Step 2/4: Type Checking        ║"
   echo "╚═══════════════════════════════════╝"

   mypy src/

   # If errors found, display them clearly
   ```

4. **Step 3: Lint with flake8**:

   ```bash
   echo "╔═══════════════════════════════════╗"
   echo "║  Step 3/4: Linting Code         ║"
   echo "╚═══════════════════════════════════╝"

   flake8 src/ tests/ --max-line-length=100

   # Common issues to check:
   # - Unused imports
   # - Line too long
   # - Trailing whitespace
   ```

5. **Step 4: Run tests with pytest**:

   ```bash
   echo "╔═══════════════════════════════════╗"
   echo "║  Step 4/4: Running Tests        ║"
   echo "╚═══════════════════════════════════╝"

   # Determine test files based on worktree
   if [[ "$WORKTREE" == "scrapers" ]]; then
     TEST_PATH="tests/test_scrapers.py tests/test_idealista.py tests/test_fotocasa.py"
   elif [[ "$WORKTREE" == "ai-agents" ]]; then
     TEST_PATH="tests/test_ai.py tests/test_filter.py tests/test_analyzer.py"
   elif [[ "$WORKTREE" == "telegram-bot" ]]; then
     TEST_PATH="tests/test_telegram.py tests/test_bot.py tests/test_notifier.py"
   elif [[ "$WORKTREE" == "database" ]]; then
     TEST_PATH="tests/test_database.py tests/test_models.py"
   else
     TEST_PATH="tests/"
   fi

   # Run with or without coverage
   if [[ "$COVERAGE_FLAG" == "true" ]]; then
     pytest $TEST_PATH --cov=src --cov-report=term --cov-report=html -v
   else
     pytest $TEST_PATH -v
   fi
   ```

6. **Display results summary**:

   **If all checks passed:**

   ```
   ╔═══════════════════════════════════════════════════════════════╗
   ║                    ✓ ALL CHECKS PASSED                        ║
   ╚═══════════════════════════════════════════════════════════════╝

   Results:
   ✓ Formatting: All files properly formatted
   ✓ Type Check: No type errors found
   ✓ Linting: No style violations
   ✓ Tests: 24 passed in 3.2s

   Code quality: ✓ Ready to commit

   Next steps:
   - Commit changes: /commit-lugar <message>
   - Or ship feature: /ship $WORKTREE
   ```

   **If any checks failed:**

   ```
   ╔═══════════════════════════════════════════════════════════════╗
   ║                    ⚠️  CHECKS FAILED                          ║
   ╚═══════════════════════════════════════════════════════════════╝

   Results:
   ✓ Formatting: All files properly formatted
   ✗ Type Check: 3 errors found in src/scrapers/idealista.py
   ✗ Linting: 5 style violations
   ✗ Tests: 2 failed, 22 passed

   Failed tests:
   - tests/test_scrapers.py::test_price_parsing
   - tests/test_scrapers.py::test_deduplication

   Fix these issues before committing.

   To debug:
   - Run specific test: pytest tests/test_scrapers.py::test_price_parsing -v -s
   - Check type errors: mypy src/scrapers/idealista.py
   - Fix linting: flake8 src/ --show-source
   ```

7. **If coverage flag was used, show coverage summary**:

   ```
   Coverage Report:
   ─────────────────────────────────────
   src/scrapers/idealista.py    87%  ✓
   src/scrapers/fotocasa.py     42%  ⚠️
   src/scrapers/manager.py      95%  ✓
   ─────────────────────────────────────
   TOTAL                        78%

   ⚠️  Coverage below 80%

   HTML report: open htmlcov/index.html
   ```

**Examples:**

- `/test-worktree` → Full quality check (auto-detect worktree)
- `/test-worktree scrapers --coverage` → Test scrapers with coverage
- `/test-worktree --quick` → Fast check (skip type checking)

**When to use:**

- Before every commit
- After making significant changes
- Before running /ship
- When PR review requests changes

**Time saved:** ~3-4 minutes per test run (all checks in one command)
