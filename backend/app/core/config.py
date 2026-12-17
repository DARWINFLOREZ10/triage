from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    # Producción por defecto: si falta la variable, no se expone la documentación.
    app_env: Literal["development", "production"] = "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
