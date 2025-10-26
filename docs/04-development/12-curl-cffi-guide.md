# curl-cffi Guide for Web Scraping

**Last Updated**: 2025-10-26
**Purpose**: Learn how to use curl-cffi for anti-bot bypass in Lugar scrapers

---

## What is curl-cffi?

**curl-cffi** is a Python HTTP client that uses `libcurl` with **TLS fingerprint spoofing** to impersonate real browsers.

**Why we use it**:
- Bypasses DataDome and similar anti-bot systems
- Mimics Chrome's TLS handshake exactly
- Works where `requests` and `httpx` fail
- No browser automation overhead (faster than Selenium/Playwright)

**Installation**:
```bash
pip install curl-cffi==0.7.0
```

---

## Quick Start

### Basic Usage

```python
from curl_cffi import requests

# Standard request (will be detected as bot)
response = requests.get("https://www.idealista.com")

# With Chrome impersonation (bypasses anti-bot)
response = requests.get(
    "https://www.idealista.com",
    impersonate="chrome110"  # ← TLS fingerprint spoofing
)

print(response.status_code)  # 200
print(response.text)  # Full HTML
```

### Available Browser Impersonations

```python
# Chrome versions
impersonate="chrome99"
impersonate="chrome100"
impersonate="chrome101"
impersonate="chrome110"  # ← Recommended (latest stable)

# Firefox
impersonate="firefox"

# Safari
impersonate="safari"
```

**Recommendation**: Use `chrome110` (most common, well-tested)

---

## How TLS Fingerprinting Works

### The Problem

When you make an HTTPS request, the TLS handshake reveals:
1. Supported TLS versions
2. Cipher suite order
3. Extension order and values
4. Compression methods

**Standard Python `requests`** has a unique fingerprint that anti-bot systems detect instantly.

### The Solution

**curl-cffi** uses libcurl to mimic a real Chrome browser's TLS fingerprint **exactly**:

```
Standard requests library:
TLS1.3, cipher order: [A, B, C, D]
extensions: [X, Y, Z]
→ Detected as bot ❌

curl-cffi with impersonate="chrome110":
TLS1.3, cipher order: [Chrome's exact order]
extensions: [Chrome's exact extensions]
→ Looks like real Chrome ✅
```

---

## Usage in Lugar Scrapers

### BaseScraper Implementation

**Location**: `src/scrapers/base.py:157`

```python
from curl_cffi import requests

response = requests.get(
    url,
    headers=self._get_session_headers(),
    timeout=settings.SCRAPE_TIMEOUT_SECONDS,
    impersonate="chrome110",  # TLS fingerprint spoofing
)
```

### Creating a New Scraper

```python
from src.scrapers.base import BaseScraper
from src.database import Listing

class MyScr

aper(BaseScraper):
    SOURCE_NAME = "example"
    BASE_URL = "https://example.com"

    async def scrape(self) -> list[Listing]:
        # Use self._fetch_url() - it handles curl-cffi automatically
        response = self._fetch_url(self.BASE_URL)
        soup = self._parse_html(response.text)

        # Parse listings
        listings = []
        for card in soup.select(".listing-card"):
            listing = self._parse_listing_card(card)
            if listing:
                listings.append(listing)

        return listings
```

**Key points**:
- Use `self._fetch_url()` - curl-cffi is built-in
- Don't use `requests.get()` directly
- TLS fingerprinting happens automatically

---

## Advanced Features

### Custom Headers

```python
response = requests.get(
    url,
    headers={
        "User-Agent": "Mozilla/5.0...",
        "Accept-Language": "es-ES",
    },
    impersonate="chrome110"
)
```

**Important**: Headers are **combined** with TLS fingerprint. Both must match for best results.

### Sessions for Cookies

```python
from curl_cffi.requests import Session

session = Session()

# Login
response = session.post(
    "https://example.com/login",
    data={"user": "me", "pass": "secret"},
    impersonate="chrome110"
)

# Subsequent requests keep cookies
response = session.get(
    "https://example.com/dashboard",
    impersonate="chrome110"
)
```

### Proxies

```python
response = requests.get(
    url,
    proxies={
        "http": "http://proxy:8080",
        "https": "http://proxy:8080"
    },
    impersonate="chrome110"
)
```

---

## Anti-Bot Detection

### Checking if Blocked

**Location**: `src/scrapers/base.py:187`

```python
def _is_blocked(self, response):
    # Check status codes
    if response.status_code in [403, 429]:
        return True

    # Check HTML for indicators
    text = response.text.lower()
    blocked_indicators = [
        "datadome",  # DataDome
        "captcha",
        "access denied",
        "please verify you are human",
    ]

    return any(indicator in text for indicator in blocked_indicators)
```

**Usage**:
```python
response = self._fetch_url(url)

if self._is_blocked(response):
    raise AntiBotDetected("Blocked by anti-bot")
```

---

## Best Practices

### 1. Use Polite Delays

```python
import asyncio

await asyncio.sleep(2)  # 2 second delay between requests
response = self._fetch_url(next_url)
```

**Why**: Even with perfect TLS fingerprinting, rapid requests trigger rate limits.

### 2. Rotate User Agents

```python
user_agents = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)...",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64)...",
]

headers = {"User-Agent": random.choice(user_agents)}
```

### 3. Match Accept-Language to Site

```python
# For Spanish sites
headers = {"Accept-Language": "es-ES,es;q=0.9"}

# For English sites
headers = {"Accept-Language": "en-US,en;q=0.9"}
```

### 4. Respect robots.txt

```python
from urllib.robotparser import RobotFileParser

rp = RobotFileParser()
rp.set_url("https://example.com/robots.txt")
rp.read()

if rp.can_fetch("*", url):
    response = self._fetch_url(url)
```

---

## Troubleshooting

### Still Getting Blocked?

**Check 1: Are you using impersonate?**
```python
# ❌ Missing impersonate
response = requests.get(url)

# ✅ With impersonate
response = requests.get(url, impersonate="chrome110")
```

**Check 2: Headers match browser**
```python
headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh...) Chrome/110.0.0.0",  # Must match Chrome 110
    "Accept": "text/html,application/xhtml+xml...",
    "Accept-Language": "es-ES,es;q=0.9",
}
```

**Check 3: Rate limiting**
```python
# Add delays
await asyncio.sleep(2)
```

### Connection Errors

```python
from curl_cffi.requests import RequestException

try:
    response = requests.get(url, impersonate="chrome110", timeout=30)
except RequestException as e:
    print(f"Request failed: {e}")
```

---

## Performance

### Speed Comparison

| Method | Speed | Anti-Bot Bypass | CPU Usage |
|--------|-------|-----------------|-----------|
| requests | Fast | ❌ No | Low |
| httpx | Fast | ❌ No | Low |
| curl-cffi | **Fast** | ✅ Yes | Low |
| Selenium | Slow | ✅ Yes | **High** |
| Playwright | Medium | ✅ Yes | Medium |

**Winner**: curl-cffi (fast + bypasses anti-bot)

### Benchmarks

```python
import time

start = time.time()
response = requests.get(url, impersonate="chrome110")
print(f"Time: {time.time() - start:.2f}s")  # ~0.5-2s typical
```

---

## Related Documentation

- [Anti-Bot Systems Guide](13-anti-bot-systems.md)
- [Scraper Best Practices](14-scraper-best-practices.md)
- [Adding Scrapers Guide](03-adding-scrapers.md)

---

**Next Steps**: Read [Anti-Bot Systems Guide](13-anti-bot-systems.md) to learn about specific anti-bot technologies.
