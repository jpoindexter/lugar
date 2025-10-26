# Test Fixtures

This directory contains static HTML/JSON fixtures for scraper testing.

## Purpose

Test fixtures provide known, controlled input data for unit tests. Unlike VCR.py cassettes (which record real HTTP responses), fixtures are:

- **Hand-crafted**: Specific scenarios and edge cases
- **Minimal**: Only the HTML/JSON needed for the test
- **Version-controlled**: Easy to review changes
- **Fast**: No VCR.py overhead

## When to use fixtures vs cassettes

**Use fixtures for**:
- Unit tests (pure parsing logic)
- Edge cases (empty results, malformed HTML)
- Error scenarios (404 pages, rate limits)
- Minimal examples (single listing card)

**Use VCR.py cassettes for**:
- Integration tests (full HTTP request/response)
- Real-world scenarios (complete search results)
- Regression tests (ensure scraper still works)

## Fixture organization

Organize by scraper and test scenario:

```
fixtures/
├── idealista/
│   ├── search_results.html          # Full search page HTML
│   ├── listing_card_basic.html      # Single listing card (minimal)
│   ├── listing_card_premium.html    # Premium listing
│   ├── listing_card_missing_price.html  # Edge case: no price
│   └── empty_results.html           # No listings found
├── fotocasa/
│   ├── search_results.html
│   └── listing_card.html
└── habitaclia/
    └── search_results.html
```

## Creating fixtures

### 1. Extract minimal HTML

From real website HTML, extract only the parts your parser uses:

```html
<!-- Full website HTML (thousands of lines) -->
<html>
  <head>...</head>
  <body>
    <nav>...</nav>
    <main>
      <article class="item">...</article>  <!-- THIS IS WHAT YOU NEED -->
    </main>
    <footer>...</footer>
  </body>
</html>

<!-- Minimal fixture (10 lines) -->
<article class="item">
  <a class="item-link" href="/inmueble/12345/">
    <span class="item-price">1.200 €/mes</span>
  </a>
  <div class="item-detail">
    <span>60 m²</span>
    <span>2 hab.</span>
  </div>
</article>
```

### 2. Create edge case fixtures

Test parser robustness with unusual but valid HTML:

```html
<!-- Missing optional fields -->
<article class="item">
  <span class="item-price">1.200 €/mes</span>
  <!-- No bedrooms, no size -->
</article>

<!-- Malformed data -->
<article class="item">
  <span class="item-price">Precio a consultar</span>  <!-- Not a number -->
  <span>60m2</span>  <!-- No space before m² -->
</article>
```

### 3. Document the fixture

Add a comment at the top explaining the scenario:

```html
<!--
Idealista listing card - Missing price edge case

This fixture tests the parser's behavior when a listing
doesn't have a price (e.g., "Precio a consultar").

Expected behavior: price should be None
-->
<article class="item">
  ...
</article>
```

## Using fixtures in tests

```python
from pathlib import Path
from bs4 import BeautifulSoup

def test_parse_listing_card():
    """Test parsing a basic Idealista listing card."""
    # Load fixture
    fixture_path = Path(__file__).parent.parent / "fixtures" / "idealista" / "listing_card_basic.html"
    html = fixture_path.read_text()

    # Parse with BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    card = soup.find("article", class_="item")

    # Extract data with scraper logic
    scraper = IdealistaScraper()
    listing = scraper._parse_listing_card(card)

    # Assert expected values
    assert listing.price == 1200
    assert listing.size == 60
    assert listing.bedrooms == 2
```

## Best practices

1. **Keep fixtures minimal**: Only include HTML your parser uses
2. **Cover edge cases**: Missing fields, malformed data, empty results
3. **Add comments**: Explain what scenario the fixture tests
4. **Keep realistic**: Use real HTML structure from target sites
5. **Version control**: Commit fixtures for reproducibility
6. **Update when needed**: If scraper logic changes, update fixtures

## Anti-bot protection note

If you need to create fixtures from protected sites (Idealista, Fotocasa):

1. **Use browser DevTools**: Copy HTML manually
2. **Playwright**: Use for one-time fixture extraction
3. **Scrub sensitive data**: Remove personal info before committing

See `docs/04-development/03-adding-scrapers.md` for details.
