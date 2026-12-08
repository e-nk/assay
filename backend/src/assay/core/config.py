from functools import lru_cache
from typing import Literal

from pydantic import PostgresDsn, SecretStr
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
    anthropic_api_key: SecretStr | None = None
    agent_model: str = "claude-sonnet-5-5"


@lru_cache
def get_settings() -> Settings:
    return Settings()
