Create a new scraper for the listing source: $ARGUMENTS

Follow these steps:

1. **Create scraper class** at `src/scrapers/$ARGUMENTS.py`:
   - Inherit from BaseScraper
   - Implement `scrape()` method with httpx + BeautifulSoup
   - Add helper methods: `_parse_price()`, `_parse_size()`, `_parse_features()`
   - Include proper error handling and logging
   - Add rate limiting (2-5 second delays)
   - Follow the pattern from `src/scrapers/base.py`

2. **Add configuration** to `config/scrapers.json`:
   - Add new source entry with enabled=true, priority=3

3. **Register scraper** in `src/scrapers/manager.py`:
   - Add to SCRAPERS dictionary

4. **Create comprehensive tests** at `tests/test_$ARGUMENTS.py`:
   - Test price parsing with various formats
   - Test size/bedroom extraction
   - Test feature detection
   - Test deduplication logic
   - Mock HTTP responses

5. **Update documentation**:
   - Add scraper to README.md
   - Document any site-specific quirks

Use Python type hints, Google-style docstrings, and follow PEP 8. Format with black.
