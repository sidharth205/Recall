from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    database_url: str = "postgresql+psycopg://recall:recall@127.0.0.1:15432/recall"
    jwt_secret: SecretStr = Field(min_length=32)  # no default on purpose
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    storage_dir: str = "storage"
    max_upload_mb: int = 20

@lru_cache
def get_settings() -> Settings:
    return Settings()
