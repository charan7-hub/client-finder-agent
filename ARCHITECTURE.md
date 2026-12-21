# Architecture

The Vite and React workspace calls the FastAPI JSON API. SQLAlchemy async sessions persist CRM records, research, reports, jobs and schedules. Neon PostgreSQL is the intended production database. SQLite is available for local development and tests.

Alembic migrations establish the CRM baseline and add intelligence and job tables. PostgreSQL installations require an explicit migration before startup. Existing baseline tables are retained.

OpenStreetMap Overpass supplies discovery results. Tavily returns website candidates for manual selection. Firecrawl extracts the selected page. NVIDIA Nemotron produces a Pydantic-validated report and score components. Scores are summed by the application.

The independent worker claims jobs from PostgreSQL and processes discovery, extraction and analysis. Jobs have leases, retries and cancellation requests. Schedules enqueue jobs at configured intervals. PostgreSQL row locking is used for claims. Concurrent PostgreSQL behaviour remains to be verified.

The current app is local-only. Authentication, role permissions and team assignment remain unfinished.
