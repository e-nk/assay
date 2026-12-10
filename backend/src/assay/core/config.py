from functools import lru_cache
from typing import Any, Literal

from pydantic import PostgresDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Assay"
    environment: Literal["local", "test", "production"] = "local"
    debug: bool = False

    database_url: PostgresDsn
    test_database_url: PostgresDsn | None = None
    reviewer_token_secret: SecretStr | None = None
    reviewer_emails: list[str] = []

    anthropic_api_key: SecretStr | None = None
    agent_provider: str = "anthropic"
    agent_model: str = "claude-haiku-5-5"
    voyage_api_key: SecretStr | None = None
    embedding_model: str = "voyage-4-lite"
    screener_prompt_version: str = "v1"
    structured_output_method: Literal["function_calling", "json_schema"] = "function_calling"
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("database_url", "test_database_url", mode="before")
    @classmethod
    def use_asyncpg_driver(cls, value: Any) -> Any:
        """Accept the plain URL hosts provide (postgres:// or postgresql://).

        SQLAlchemy needs the asyncpg driver in the scheme. Railway, Heroku and most
        managed databases hand out the plain form, so normalise it here.
        """
        if isinstance(value, str):
            for prefix in ("postgres://", "postgresql://"):
                if value.startswith(prefix):
                    return "postgresql+asyncpg://" + value.removeprefix(prefix)
        return value

    @property
    def psycopg_database_url(self) -> str:
        """Same database, in the plain form psycopg expects (LangGraph, Procrastinate)."""
        return str(self.database_url).replace("postgresql+asyncpg://", "postgresql://")


@lru_cache
def get_settings() -> Settings:
    return Settings()
