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
        # .env.local (Neon CLI) wins over .env when both set the same key.
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    site_name: str = "North Ridge Open Pit"
    site_timezone: str = "Australia/Perth"
    database_path: str = ""
    # Neon (or any Postgres). When set, SQLite is unused.
    database_url: str = ""
    seed_on_empty: bool = True
    # Built desk for the Render image. Empty means API-only (local Vite).
    static_dir: str = ""
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    # ollama talks to a model on this machine. openai is any compatible host.
    # fallback never calls a model; capture uses the on-site rules only.
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 25.0

    def resolved_database_path(self) -> Path:
        if self.database_path.strip():
            return Path(self.database_path)
        return BACKEND_ROOT / "data" / "pitboard.sqlite3"

    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]
