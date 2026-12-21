# Team Taurus Client Intelligence

The current application provides a local CRM workspace, lead notes, research records, draft approvals, follow-up reminders and an OpenStreetMap discovery form. Discovery searches by coordinates and radius and records source identifiers. Approval records a local decision and sends no email.

## Local development

Install Python 3.12+ and Node.js 20+. On Windows, from the project root

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Set-Location frontend
npm.cmd install
Set-Location ..
.\.venv\Scripts\python.exe start.py
```

On Linux, create the environment with `python3 -m venv .venv`, install requirements using `.venv/bin/python -m pip`, run `npm install` in frontend, then run `.venv/bin/python start.py`.

Open http://127.0.0.1:5173. API documentation is at http://127.0.0.1:8000/docs. Stop both processes with Ctrl+C. No containers are required.

The current default is a local SQLite database. For PostgreSQL, set `DATABASE_URL` to a SQLAlchemy async PostgreSQL connection URL before starting. Neon connectivity has not been verified. Do not commit credentials.

## Verification and limitations

See [PROJECT_STATUS.md](PROJECT_STATUS.md). The application lacks the requested production access controls and must remain local. The frontend currently uses Vite and React. Production integrations, migrations, worker scheduling and the remaining requested features are unfinished.
