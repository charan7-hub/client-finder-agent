# Team Taurus Client Intelligence

The local workspace includes CRM records, notes, discovery, website research, AI reports, scores, CSV export and job monitoring. Configure provider credentials before using research. Draft approval records a local decision and sends no email.

## Windows development

Install Python 3.12+ and Node.js 20+. From the project root

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Set-Location frontend
npm.cmd install
Set-Location ..
.\.venv\Scripts\python.exe start.py
```

On Linux create the environment with `python3 -m venv .venv`, install requirements using `.venv/bin/python -m pip`, run `npm install` in frontend, then run `.venv/bin/python start.py`.

Open http://127.0.0.1:5173. API documentation is at http://127.0.0.1:8000/docs. The launcher starts the API, frontend and worker. Stop them with Ctrl+C.

## Database and providers

Development defaults to SQLite. For Neon set `DATABASE_URL` to a SQLAlchemy async PostgreSQL URL and `APP_ENV=production`. From backend run `python -m alembic upgrade head` before starting. See [ENVIRONMENT_SETUP.md](ENVIRONMENT_SETUP.md) for configuration.

## Status

See [PROJECT_STATUS.md](PROJECT_STATUS.md) and [TEST_REPORT.md](TEST_REPORT.md). The application must remain local until outstanding production access controls and verification are completed. See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md).
