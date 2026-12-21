# Test report

The latest local run passed 8 backend tests, 8 frontend tests and the Vite production build. The backend emitted one Starlette deprecation warning.

Backend coverage includes CRM workflows, simulated discovery and research providers, score boundaries, CSV export, a fresh SQLite migration, queue execution, retry, expired-lease recovery and schedule controls. Frontend tests cover lead search and API response handling.

No live Neon, NVIDIA, Firecrawl, Tavily or OpenStreetMap calls were verified in this run. PostgreSQL locking, worker crash recovery, real browser flows, Windows fresh installation and production deployment remain unverified. Authentication and permission tests have not been performed.

Run the suites from backend with `python -m pytest` and from frontend with `npm test` and `npm run build`.

