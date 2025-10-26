# Anti-Bot Systems Guide

**Last Updated**: 2025-10-26
**Purpose**: Understand and bypass common anti-bot protection systems

---

## Common Anti-Bot Systems

### 1. DataDome

**Used by**: Idealista, Fotocasa, many Spanish real estate sites

**Detection methods**:
- TLS fingerprinting
- JavaScript challenge
- Mouse movement tracking
- Request patterns

**Bypass strategy**:
```python
# Use curl-cffi with Chrome impersonation
from curl_cffi import requests

response = requests.get(
    url,
    impersonate="chrome110",  # Match TLS fingerprint
    headers={
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36",
        "Accept-Language": "es-ES,es;q=0.9",
    }
)
```

**Indicators in HTML**:
- `datadome` in page source
- Cookie: `datadome=...`
- JavaScript: `window.ddjskey`

### 2. Cloudflare

**Detection methods**:
- Browser check (JavaScript)
- CAPTCHA challenge
- Rate limiting

**Bypass**: curl-cffi usually works, but for JavaScript challenges, use Playwright

### 3. Geetest CAPTCHA

**Visual**: Slide puzzle, click verification

**Bypass**: **Cannot automate** - requires human solving or CAPTCHA solving service

---

## Detection Strategies

### Check if Blocked

```python
def _is_blocked(self, response):
    # Status codes
    if response.status_code in [403, 429, 503]:
        return True

    # HTML indicators
    text = response.text.lower()
    indicators = [
        "datadome",
        "captcha",
        "access denied",
        "please verify you are human",
        "rate limit",
        "cloudflare",
    ]

    return any(ind in text for ind in indicators)
```

---

## Bypass Techniques

### 1. TLS Fingerprinting (Primary)

**Problem**: Python's `requests` has a unique TLS handshake

**Solution**: Use curl-cffi
```python
from curl_cffi import requests

response = requests.get(url, impersonate="chrome110")
```

### 2. Request Headers

Match real browser headers exactly:
```python
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}
```

### 3. Rate Limiting

```python
import asyncio

for page in range(1, 11):
    await asyncio.sleep(2)  # 2 seconds between requests
    response = self._fetch_url(build_url(page))
```

### 4. User Agent Rotation (Optional)

```python
import random

user_agents = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
    "Mozilla/5.0 (X11; Linux x86_64)...",
]

headers = {"User-Agent": random.choice(user_agents)}
```

---

## Handling Blocks

### Graceful Degradation

```python
from src.scrapers.base import AntiBotDetected

try:
    response = self._fetch_url(url)
except AntiBotDetected:
    self.logger.warning("anti_bot_detected", source=self.SOURCE_NAME)
    # Fall back to cached data or skip
    return []
```

### Exponential Backoff

```python
from tenacity import retry, wait_exponential, stop_after_attempt

@retry(wait=wait_exponential(min=2, max=60), stop=stop_after_attempt(5))
def fetch_with_retry(url):
    response = requests.get(url, impersonate="chrome110")
    if is_blocked(response):
        raise AntiBotDetected()
    return response
```

---

## Best Practices

1. **Always use curl-cffi** with `impersonate="chrome110"`
2. **Add delays** (2-5 seconds between requests)
3. **Match headers** to browser exactly
4. **Respect robots.txt**
5. **Monitor for blocks** and adapt
6. **Don't hammer servers** - be polite

---

## Related Documentation

- [curl-cffi Guide](12-curl-cffi-guide.md)
- [Scraper Best Practices](14-scraper-best-practices.md)

**Next**: Read [Scraper Best Practices](14-scraper-best-practices.md)
