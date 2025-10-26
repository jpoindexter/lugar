Manually test scraper: $ARGUMENTS

Parse arguments:

- Scraper name: "idealista", "fotocasa", or "all"
- Flags: --verbose (detailed output), --limit N (max listings), --save (write to DB), --dry-run (don't save)

Steps:

1. **Set up test environment**:
   - Use Docker: `docker-compose exec scraper-worker python -c "..."`
   - OR activate venv and run locally

2. **Import and initialize scraper(s)**:

   ```python
   from src.scrapers.idealista import IdealistaScraper
   from src.scrapers.manager import ScraperManager
   import asyncio
   ```

3. **Configure test run**:
   - Load preferences from config/preferences.json
   - Set up logging (INFO or DEBUG based on --verbose)
   - Prepare database session if --save flag

4. **Execute scraping**:

   ```python
   async def test_scrape():
       scraper = IdealistaScraper()  # or loop through all
       listings = await scraper.scrape()

       print(f"Found {len(listings)} listings")

       for i, listing in enumerate(listings[:limit]):
           print(f"\n--- Listing {i+1} ---")
           print(f"Title: {listing.title}")
           print(f"Price: {listing.price}€")
           print(f"Size: {listing.size}m²")
           print(f"Location: {listing.location}")
           print(f"URL: {listing.url}")

           if save_flag:
               # Save to database
               pass

   asyncio.run(test_scrape())
   ```

5. **Display results**:
   - Summary: total listings, new vs duplicates, errors
   - Sample listing details
   - Performance metrics (time, requests made)
   - Any parsing errors or warnings

6. **Suggest next steps**:
   - If errors: "Check HTML structure at <URL>"
   - If successful: "Run /test-ai filter <listing_id> to test AI scoring"
