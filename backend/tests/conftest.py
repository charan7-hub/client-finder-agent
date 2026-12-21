import os
import tempfile
from pathlib import Path

_database_dir = tempfile.TemporaryDirectory()
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + (Path(_database_dir.name) / "test.db").as_posix()
