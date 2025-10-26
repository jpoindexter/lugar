Run complete pre-commit quality checks: format → lint → type check → test.

This is the most thorough quality check - run before important commits or PRs.

Steps:

1. **Display check overview**:

   ```bash
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║          PRE-COMMIT QUALITY CHECKS                            ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   echo ""
   echo "Running 4 quality checks:"
   echo "  1. Code formatting (black)"
   echo "  2. Linting (flake8)"
   echo "  3. Type checking (mypy)"
   echo "  4. Test suite (pytest + coverage)"
   echo ""
   ```

2. **Check 1: Code Formatting**:

   ```bash
   echo "═══════════════════════════════════════════════════════════════"
   echo "CHECK 1/4: Code Formatting (black)"
   echo "═══════════════════════════════════════════════════════════════"

   black src/ tests/ --check --diff

   if [[ $? -eq 0 ]]; then
     echo "✓ All files properly formatted"
     FORMAT_PASS=true
   else
     echo ""
     echo "⚠️  Formatting issues found. Auto-fixing..."
     black src/ tests/

     echo "✓ Files reformatted"
     FORMAT_PASS=true
   fi
   ```

3. **Check 2: Linting**:

   ```bash
   echo ""
   echo "═══════════════════════════════════════════════════════════════"
   echo "CHECK 2/4: Linting (flake8)"
   echo "═══════════════════════════════════════════════════════════════"

   flake8 src/ tests/ --max-line-length=100 --show-source --statistics

   if [[ $? -eq 0 ]]; then
     echo "✓ No linting issues found"
     LINT_PASS=true
   else
     echo "✗ Linting issues found (see above)"
     LINT_PASS=false
   fi
   ```

4. **Check 3: Type Checking**:

   ```bash
   echo ""
   echo "═══════════════════════════════════════════════════════════════"
   echo "CHECK 3/4: Type Checking (mypy)"
   echo "═══════════════════════════════════════════════════════════════"

   mypy src/ --pretty

   if [[ $? -eq 0 ]]; then
     echo "✓ No type errors found"
     TYPE_PASS=true
   else
     echo "✗ Type errors found (see above)"
     TYPE_PASS=false
   fi
   ```

5. **Check 4: Tests + Coverage**:

   ```bash
   echo ""
   echo "═══════════════════════════════════════════════════════════════"
   echo "CHECK 4/4: Test Suite + Coverage (pytest)"
   echo "═══════════════════════════════════════════════════════════════"

   pytest --cov=src --cov-report=term --cov-report=html -v

   TEST_EXIT=$?

   if [[ $TEST_EXIT -eq 0 ]]; then
     echo "✓ All tests passing"
     TEST_PASS=true
   else
     echo "✗ Some tests failed"
     TEST_PASS=false
   fi

   # Extract coverage percentage
   COVERAGE=$(pytest --cov=src --cov-report=term | grep "TOTAL" | awk '{print $4}')

   if [[ -n "$COVERAGE" ]]; then
     echo ""
     echo "Code coverage: $COVERAGE"

     # Check if coverage is above threshold (80%)
     COVERAGE_NUM=${COVERAGE%?}  # Remove % sign
     if [[ $COVERAGE_NUM -ge 80 ]]; then
       echo "✓ Coverage above 80% threshold"
       COVERAGE_PASS=true
     else
       echo "⚠️  Coverage below 80% threshold"
       COVERAGE_PASS=false
     fi
   fi
   ```

6. **Generate combined report**:

   ```bash
   echo ""
   echo "╔═══════════════════════════════════════════════════════════════╗"
   echo "║                    QUALITY CHECK RESULTS                      ║"
   echo "╚═══════════════════════════════════════════════════════════════╝"

   echo ""
   echo "Results Summary:"
   echo "─────────────────────────────────────────────────────────────────"

   [[ "$FORMAT_PASS" == "true" ]] && echo "  ✓ Formatting" || echo "  ✗ Formatting"
   [[ "$LINT_PASS" == "true" ]] && echo "  ✓ Linting" || echo "  ✗ Linting"
   [[ "$TYPE_PASS" == "true" ]] && echo "  ✓ Type Checking" || echo "  ✗ Type Checking"
   [[ "$TEST_PASS" == "true" ]] && echo "  ✓ Tests" || echo "  ✗ Tests"
   [[ "$COVERAGE_PASS" == "true" ]] && echo "  ✓ Coverage ($COVERAGE)" || echo "  ⚠️  Coverage ($COVERAGE)"

   # Count failures
   FAILURES=0
   [[ "$FORMAT_PASS" != "true" ]] && ((FAILURES++))
   [[ "$LINT_PASS" != "true" ]] && ((FAILURES++))
   [[ "$TYPE_PASS" != "true" ]] && ((FAILURES++))
   [[ "$TEST_PASS" != "true" ]] && ((FAILURES++))
   ```

7. **Display final verdict**:

   ```bash
   echo ""
   echo "─────────────────────────────────────────────────────────────────"

   if [[ $FAILURES -eq 0 ]]; then
     echo ""
     echo "╔═══════════════════════════════════════════════════════════════╗"
     echo "║              ✓ ALL QUALITY CHECKS PASSED                      ║"
     echo "╚═══════════════════════════════════════════════════════════════╝"

     echo ""
     echo "✅ Code is ready to commit!"
     echo ""
     echo "Next steps:"
     echo "  /commit-lugar <message>  - Commit changes"
     echo "  /ship                    - Ship feature (commit + push + PR)"

     exit 0
   else
     echo ""
     echo "╔═══════════════════════════════════════════════════════════════╗"
     echo "║            ⚠️  QUALITY CHECKS FAILED ($FAILURES)              ║"
     echo "╚═══════════════════════════════════════════════════════════════╝"

     echo ""
     echo "Fix these issues before committing:"

     if [[ "$LINT_PASS" != "true" ]]; then
       echo ""
       echo "Linting issues:"
       echo "  - Run: flake8 src/ tests/ --show-source"
       echo "  - Fix common issues: unused imports, line length, etc."
     fi

     if [[ "$TYPE_PASS" != "true" ]]; then
       echo ""
       echo "Type errors:"
       echo "  - Run: mypy src/ --pretty"
       echo "  - Add type hints to functions"
       echo "  - Fix incompatible type assignments"
     fi

     if [[ "$TEST_PASS" != "true" ]]; then
       echo ""
       echo "Test failures:"
       echo "  - Run: pytest -v -s"
       echo "  - Fix failing tests before committing"
     fi

     if [[ "$COVERAGE_PASS" != "true" ]]; then
       echo ""
       echo "Coverage warnings:"
       echo "  - Add tests for uncovered code"
       echo "  - View report: open htmlcov/index.html"
     fi

     echo ""
     echo "Re-run after fixes: /pre-commit-check"

     exit 1
   fi
   ```

**Examples:**

- `/pre-commit-check` → Run all quality checks

**When to use:**

- Before creating a PR
- Before important commits
- After major refactoring
- When setting up CI/CD
- Before merging to main

**Checks performed:**

1. **Formatting (black)** - Auto-fixes if needed
2. **Linting (flake8)** - Style violations, unused imports, etc.
3. **Type Checking (mypy)** - Type hint validation
4. **Tests (pytest)** - Full test suite with coverage

**Quality gates:**

- All tests must pass
- No linting errors
- No type errors
- Coverage should be ≥80%

**Output files:**

- `htmlcov/index.html` - Coverage report (viewable in browser)

**Time saved:** ~5 minutes per check (all checks in one command vs running separately)

**Difference from /test-worktree:**

- `/test-worktree` - Quick checks for specific worktree
- `/pre-commit-check` - Comprehensive checks for entire codebase
