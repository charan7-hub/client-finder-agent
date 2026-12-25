# Test report

## ZIP and map verification

The latest run passed 9 backend tests, 8 frontend tests and the production build. A browser session against an isolated local database verified PIN 560001 and ZIP 10001 lookup, visible map tiles, zoom controls, discovery submission, CRM editing, notes, research, draft approval, follow-up cancellation and schedule pause/resume.

Live OpenStreetMap discovery imported 50 Bengaluru businesses. An HTTP 406 from Overpass was traced to the default HTTP client identification and corrected with an application User-Agent. The browser also exposed stale lead lists after jobs completed; navigation now refreshes data.

NVIDIA, Firecrawl and Tavily credentials were not configured in the test environment. Their live workflows remain unverified. The browser test used an isolated database and did not modify the user's existing lead database.

## Earlier checks

The latest local run passed 8 backend tests, 8 frontend tests and the Vite production build. The backend emitted one Starlette deprecation warning.

Backend coverage includes CRM workflows, simulated discovery and research providers, score boundaries, CSV export, a fresh SQLite migration, queue execution, retry, expired-lease recovery and schedule controls. Frontend tests cover lead search and API response handling.

No live Neon, NVIDIA, Firecrawl, Tavily or OpenStreetMap calls were verified in this run. PostgreSQL locking, worker crash recovery, real browser flows, Windows fresh installation and production deployment remain unverified. Authentication and permission tests have not been performed.

Run the suites from backend with `python -m pytest` and from frontend with `npm test` and `npm run build`.

