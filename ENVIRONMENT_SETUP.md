# Environment setup

Copy `backend/.env.example` to `backend/.env`. Root `.env` is also supported. Environment variables take precedence over files. Copy `frontend/.env.example` to `frontend/.env` if a custom API URL is needed.

For local development use `APP_ENV=development` and leave `DATABASE_URL` empty. For PostgreSQL, obtain a connection string from your Neon project dashboard and use the SQLAlchemy `postgresql+asyncpg://` scheme. Set `APP_ENV=production` for deployment. Production requires a PostgreSQL URL.

Create provider credentials in the NVIDIA API Catalog, Firecrawl dashboard and Tavily dashboard. Set `NVIDIA_API_KEY`, `FIRECRAWL_API_KEY` and `TAVILY_API_KEY` in the backend environment. Set `NVIDIA_MODEL` to the model enabled for your NVIDIA account. Overpass discovery requires no API key.

`FRONTEND_URL` is the browser origin. `VITE_API_URL` is optional and defaults to the Vite API proxy. `WORKER_POLL_INTERVAL_SECONDS` controls worker polling.

Run migrations from backend with `python -m alembic upgrade head` before starting against PostgreSQL. Do not commit local environment files.
