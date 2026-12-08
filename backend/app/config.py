"""Runtime settings.

Environment variables and an optional repo-root `.env` override the defaults.
Secrets never have a default value.
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    site_name: str = "North Ridge Open Pit"
    site_timezone: str = "Australia/Perth"
    database_path: str = ""
    seed_on_empty: bool = True
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    def resolved_database_path(self) -> Path:
        if self.database_path.strip():
            return Path(self.database_path)
        return BACKEND_ROOT / "data" / "pitboard.sqlite3"

    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]
