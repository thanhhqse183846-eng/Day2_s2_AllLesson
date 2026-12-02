from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_chat_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "gemini-embedding-001"

    sample_repo_url: str = "https://github.com/encode/starlette.git"
    sample_branch: str = "main"
    sample_commit_sha: str = "f921737aae354097d45aa95d3fbad0c1b2af0447"

    snapshot_base_dir: Path = Path(__file__).resolve().parent.parent / "data" / "snapshots"
    max_files: int = 500
    max_total_bytes: int = 20_971_520
    rate_limit_per_minute: int = 20
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    allowed_origin_regex: str = r"https://.*\.vercel\.app"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


settings = Settings()
