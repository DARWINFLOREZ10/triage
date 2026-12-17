from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # Producción por defecto: si falta la variable, no se expone la documentación.
    app_env: Literal["development", "production"] = "production"

    postgres_user: str = "triage"
    postgres_password: SecretStr
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_db: str = "triage"
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: SecretStr = Field(min_length=32)
    session_minutes: int = 60
    login_max_attempts: int = 5
    login_window_seconds: int = 900

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
