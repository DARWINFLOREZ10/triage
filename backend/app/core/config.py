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
    # En una base remota usar "verify-full", que además comprueba el certificado.
    postgres_sslmode: Literal["prefer", "require", "verify-full"] = "prefer"
    # Proxies propios delante de la API. Con 0 se ignora X-Forwarded-For.
    trusted_proxy_hops: int = Field(default=0, ge=0, le=5)
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: SecretStr = Field(min_length=32)
    session_minutes: int = 60
    login_max_attempts: int = 5
    login_window_seconds: int = 900
    api_requests_per_minute: int = 120

    gemini_api_key: SecretStr = SecretStr("")
    embedding_model: str = "gemini-embedding-001"
    max_upload_bytes: int = 5 * 1024 * 1024
    generation_model: str = "gemini-3.5-flash-lite"
    chat_questions_per_minute: int = 10
    search_limit: int = 5
    alert_webhook_secret: SecretStr = SecretStr("")
    alert_signature_tolerance_seconds: int = 300
    alerts_per_minute: int = 60
    investigations_per_day: int = 50
    proposal_ttl_minutes: int = 30

    # El acceso de invitado queda cerrado salvo que se active expresamente.
    demo_mode: bool = False
    guests_per_hour_per_ip: int = 5
    guests_per_day: int = 100
    guest_lifetime_hours: int = 24
    guest_questions_per_day: int = 100
    demo_incidents_per_minute: int = 3
    demo_incidents_per_day: int = 30

    @property
    def database_url(self) -> URL:
        query = {"sslmode": self.postgres_sslmode}
        if self.postgres_sslmode == "verify-full":
            query["sslrootcert"] = "system"
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
            query=query,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
