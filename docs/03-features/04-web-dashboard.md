# Web Dashboard (Future Feature)

The web dashboard is a planned future feature for browsing and managing listings.

## Planned Features

### Browse Listings

- Grid/list view of all scraped listings
- Filter by price, size, neighborhood, score
- Sort by date, price, score, distance
- Search by keywords
- Map view showing all listings

### Listing Details

- Full listing information
- Photo gallery
- AI analysis and score
- Price history chart
- Neighborhood information
- Similar listings

### User Actions

- Mark as favorite
- Mark as viewed
- Hide listing
- Add private notes
- Share with partner
- Schedule viewing reminder

### Comparison Tool

- Side-by-side comparison of 2-4 listings
- Highlight differences
- Pros/cons summary
- AI recommendation for best choice

### Dashboard & Statistics

- Total listings tracked
- New listings today/week
- Average scores
- Price trends by neighborhood
- Your activity (views, favorites)
- Search history

### Settings

- Edit search criteria via web form
- Manage notification preferences
- Configure scraper sources
- View/export all data
- System health monitoring

## Tech Stack (Planned)

- **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind, shadcn/ui
- **State Management:** Zustand
- **Data Fetching:** React Query
- **Maps:** Mapbox GL or Google Maps
- **Charts:** Recharts or Chart.js
- **Auth:** NextAuth.js (future multi-user)

## Implementation Priority

**Phase 1 (MVP):**
Currently focused on Telegram bot. Web dashboard is not critical for initial use.

**Phase 2 (Nice-to-have):**
Basic listing browser and filters.

**Phase 3 (Full-featured):**
All comparison, analysis, and management features.

## Mockups

(To be added)

## Why Telegram First?

- Faster to build (no frontend needed)
- Better for instant notifications
- Works on all devices
- No hosting required for UI
- Lightweight and fast

Web dashboard adds:

- Better for reviewing many listings at once
- Richer visualizations (maps, charts)
- More complex filtering
- Better for comparing listings

## When Will This Be Built?

After core MVP is stable and being used successfully for apartment hunting. Estimated: 2-4 weeks after MVP deployment.

## Next Steps

- Focus on MVP (Telegram bot)
- Gather user feedback
- Design mockups
- Implement in phases

## Resources

- [Next.js Docs](https://nextjs.org/docs)
- [shadcn/ui](https://ui.shadcn.com/)
- [Tailwind CSS](https://tailwindcss.com/)

---

*This feature is planned but not yet implemented. Check back later for updates.*
