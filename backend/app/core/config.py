"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
INTELLIGENCE_DIR = ROOT_DIR / "intelligence"
TRAINED_MODELS_DIR = INTELLIGENCE_DIR / "trained_models"


class Settings(BaseSettings):
    """Typed application settings for BloomHealth."""

    app_name: str = "BloomHealth"
    app_env: str = "development"
    secret_key: str = "bloomhealth-demo-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'bloomhealth.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    cors_origin_regex: str = ""
    demo_admin_email: str = "admin@bloomhealth.demo"
    demo_admin_password: str = "bloomhealth-demo"
    allow_public_demo_mutations: bool = True
    random_seed: int = 42

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
