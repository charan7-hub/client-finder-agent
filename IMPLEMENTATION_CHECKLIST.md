# Implementation checklist

| Component | State | Verification |
|---|---|---|
| Existing CRM | Implemented | Local API workflow tests |
| Environment settings | Implemented | Local startup and migration tests |
| PostgreSQL and Alembic | Migration files implemented | SQLite migration test only |
| OpenStreetMap discovery | Implemented | Simulated provider test |
| Website selection and Tavily search | Implemented | Simulated provider test |
| Firecrawl extraction | Single selected page implemented | Simulated provider test |
| Nemotron analysis and scores | Implemented | Simulated response and score boundary tests |
| Jobs and schedules | Implemented | Local queue, cancellation and schedule tests |
| CSV export | Implemented | Local API test |
| Team assignments | Unfinished | None |
| Authentication and permissions | Unfinished | Independent implementation required |
| Live providers and Neon | Unverified | Authorized credentials required |
| Browser end-to-end | Unverified | Local browser access required |
| Production deployment | Not ready | See deployment guide |
