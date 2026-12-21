import os
import subprocess
import sys
from pathlib import Path


def test_migrations_on_fresh_database(tmp_path):
    database = tmp_path / "migration.db"
    env = {**os.environ, "APP_ENV": "test", "DATABASE_URL": "sqlite+aiosqlite:///" + database.as_posix()}
    root = Path(__file__).resolve().parents[1]
    for command in (["upgrade", "head"], ["current"]):
        result = subprocess.run([sys.executable, "-m", "alembic", *command],
                                cwd=root, env=env, capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
    assert "0003_jobs" in result.stdout
