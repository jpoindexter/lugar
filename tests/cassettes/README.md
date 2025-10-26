# VCR.py Cassettes

This directory contains recorded HTTP interactions for deterministic testing.

## What are cassettes?

VCR.py cassettes are YAML files that record HTTP request/response pairs. When tests run, VCR.py replays these recorded responses instead of making real HTTP calls. This makes tests:

- **Faster**: No network latency
- **Deterministic**: Same responses every time
- **Reliable**: Tests work offline
- **Safe**: No real API calls (no rate limits, costs, or side effects)

## Recording cassettes

To record or update cassettes, run tests with `--record-mode`:

```bash
# Record new cassettes (only if cassette doesn't exist)
pytest --record-mode=once tests/integration/

# Re-record all cassettes (updates existing)
pytest --record-mode=all tests/integration/

# Never record (use existing cassettes only, fail if missing)
pytest --record-mode=none tests/integration/
```

## Cassette organization

Cassettes are named after the test that creates them:

```
cassettes/
├── test_idealista_scraper/
│   ├── test_search_results.yaml
│   └── test_listing_details.yaml
├── test_fotocasa_scraper/
│   └── test_search_results.yaml
└── test_habitaclia_scraper/
    └── test_search_results.yaml
```

## Security considerations

**IMPORTANT**: Cassettes may contain sensitive data (API keys, tokens, personal info).

Before committing cassettes:

1. **Review the cassette content** for sensitive data
2. **Filter sensitive headers** (Authorization, Cookie, etc.)
3. **Scrub sensitive response data** (API keys, user data)

VCR.py filter configuration in `conftest.py`:

```python
@pytest.fixture(scope="module")
def vcr_config():
    return {
        "filter_headers": ["authorization", "cookie"],
        "filter_query_parameters": ["api_key", "token"],
        "filter_post_data_parameters": ["password", "secret"],
        "before_record_response": scrub_response_data,
    }
```

## When to update cassettes

Update cassettes when:

- Scraper logic changes (new fields extracted)
- Target website HTML structure changes
- Test scenarios expand (new edge cases)

## Troubleshooting

**Test fails with "CassetteNotFoundError"**:
- Run with `--record-mode=once` to create missing cassette

**Test fails with "CannotOverwriteExistingCassetteException"**:
- Cassette exists but request doesn't match
- Run with `--record-mode=all` to re-record

**Cassette is outdated (website changed)**:
- Delete the cassette file
- Run with `--record-mode=once` to re-record

## Best practices

1. **Keep cassettes minimal**: Only record what tests need
2. **Use descriptive names**: `test_price_parsing.yaml` > `test_1.yaml`
3. **Review before committing**: Check for sensitive data
4. **Version control cassettes**: Commit to git for reproducibility
5. **Update regularly**: Re-record when websites change
