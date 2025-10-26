Test the AI agent: $ARGUMENTS

Parse the arguments to determine:

- Agent type: "filter" or "analyze" (first word)
- Listing ID: optional numeric ID (second word)

Steps:

1. **Set up test environment**:
   - Load environment variables from .env
   - Initialize database connection
   - Import the appropriate agent (FilterAgent or AnalyzeAgent)

2. **Get test listing**:
   - If listing ID provided: Fetch from database
   - If no ID: Use the most recent listing OR create mock listing data

3. **Load search criteria** from `config/preferences.json`

4. **Run the agent**:
   - For FilterAgent: Call `score(listing, criteria)` and display score + reasoning
   - For AnalyzeAgent: Call `analyze(listing)` and display red flags, pricing analysis, insights

5. **Display results**:
   - Show listing details (price, size, location, features)
   - Show AI response formatted nicely
   - Show token usage and cost estimate
   - If score-based, show threshold comparison

6. **Offer to test with different criteria**:
   - Suggest modifications to test edge cases

Run this in a Docker container if possible: `docker-compose exec scraper-worker python -c "..."`
