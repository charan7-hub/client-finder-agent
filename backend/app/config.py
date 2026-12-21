from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator, SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", ROOT / "backend" / ".env"),
        env_file_encoding="utf-8", extra="ignore",
    )
    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = ""
    frontend_url: str = "http://localhost:5173"
    nvidia_api_key: SecretStr = SecretStr("")
    nvidia_model: str = "nvidia/nemotron-3-nano-30b-a3b"
    firecrawl_api_key: SecretStr = SecretStr("")
    tavily_api_key: SecretStr = SecretStr("")
    worker_poll_interval_seconds: float = Field(default=3, gt=0)

    @model_validator(mode="after")
    def check_database(self):
        if self.app_env == "production" and not self.database_url.startswith("postgresql+asyncpg://"):
            raise ValueError("Production requires a PostgreSQL asyncpg DATABASE_URL")
        return self

    @property
    def effective_database_url(self):
        return self.database_url or "sqlite+aiosqlite:///./taurus.db"


@lru_cache
def get_settings():
    return Settings()
