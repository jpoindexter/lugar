Run tests: $ARGUMENTS

Parse the test scope:

- "scrapers" → tests/test_scrapers.py and tests/test_*_scraper.py
- "ai" → tests/test_ai.py, tests/test_filter.py, tests/test_analyzer.py
- "telegram" → tests/test_telegram.py
- "integration" → tests/integration/
- "coverage" → All tests with HTML coverage report
- "all" → Complete test suite
- Specific test name: Run only that test with -v -s

Steps:

1. **Determine pytest command**:

   ```bash
   # For specific patterns:
   pytest tests/test_scrapers.py -v

   # For keyword match:
   pytest -k "$ARGUMENTS" -v -s

   # For coverage:
   pytest --cov=src --cov-report=html --cov-report=term

   # For integration:
   pytest tests/integration/ --log-cli-level=INFO
   ```

2. **Run in Docker if available**:

   ```bash
   docker-compose exec scraper-worker pytest <args>
   ```

3. **Display results**:
   - Show test summary (passed/failed/skipped)
   - If failures: Show full error output
   - If coverage: Show coverage percentage and open HTML report
   - Show slowest tests (--durations=10 if verbose)

4. **Suggest fixes for failures**:
   - Parse error messages for common issues
   - Suggest next steps (e.g., "Check database connection", "Mock external API")

5. **Generate test if none exist**:
   - If testing new code without tests, offer to create test file
