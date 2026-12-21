# Deployment guide

Deployment is not yet approved for team use. Authentication, permissions, live integration tests and production verification are outstanding.

For an authorized staging database, set `APP_ENV=production` and `DATABASE_URL` to the Neon asyncpg connection URL. Back up the database through Neon before applying migrations. From backend run `python -m alembic upgrade head` and `python -m alembic current`. Never downgrade the baseline automatically.

Run the API from backend with `python -m uvicorn app.main:app` and the worker in a separate process with `python -m app.worker`. Build the frontend with `npm run build`. A native Node.js or static web server can serve the generated files after the remaining production work is completed.

This deployment procedure has not been verified against OCI or Neon. Keep the application local until the outstanding requirements are completed.
