"""Application settings, loaded from environment variables / .env.

Nothing here should ever be hardcoded — every secret or environment-specific
value comes from the process environment so the same image runs in dev,
staging, and prod with only the .env file changing.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_name: str = "AMA Researcher"
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    api_base_path: str = Field(default="/api")
    frontend_origin: str = Field(default="http://localhost:3000")

    # --- OpenAI ---
    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4o")
    openai_max_output_tokens: int = Field(default=4000)

    # --- Search provider ---
    search_provider: str = Field(default="openai")  # "openai" | "tavily" | "none"
    tavily_api_key: str = Field(default="")

    # --- Database ---
    database_url: str = Field(
        default="postgresql+asyncpg://ama:ama@localhost:5432/ama_researcher"
    )

    # --- Auth ---
    jwt_secret_key: str = Field(default="")
    jwt_algorithm: str = Field(default="HS256")
    jwt_expire_minutes: int = Field(default=60 * 24)

    # --- Files ---
    upload_dir: str = Field(default="./uploads")
    max_upload_mb: int = Field(default=15)
    allowed_upload_extensions: tuple[str, ...] = (".pdf", ".docx", ".txt", ".md")

    # --- Rate limiting ---
    rate_limit_research_per_hour: int = Field(default=10)
    rate_limit_chat_per_minute: int = Field(default=20)

    # --- Cost estimation (USD per 1K tokens); override per model via env if needed ---
    cost_input_per_1k: float = Field(default=0.005)
    cost_output_per_1k: float = Field(default=0.015)

    @property
    def is_openai_configured(self) -> bool:
        return bool(self.openai_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
