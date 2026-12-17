"""Configuration loader using pydantic-settings."""

from pathlib import Path

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


_CONFIG_PATH = Path(__file__).parent.parent / "config.yaml"


def _load_yaml() -> dict:
    with open(_CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Settings(BaseSettings):
    base_url: str = "https://statsapi.mlb.com/api/v1"
    retry_delay_seconds: float = Field(default=1.0, ge=0)
    retry_backoff_factor: float = Field(default=2.0, ge=1.0)
    retry_max_delay_seconds: float = Field(default=30.0, ge=0)
    retry_max_attempts: int = Field(default=5, ge=1, le=20)
    http_timeout_seconds: float = Field(default=30.0, ge=1.0)
    http_user_agent: str = "beisbol-analitica-scraper/1.0"
    people_batch_size: int = Field(default=100, ge=1)
    default_batch_size: int = Field(default=500, ge=1)
    default_workers: int = Field(default=10, ge=1)
    default_db_connection: str = "sqlite:///baseball.db"

    model_config = {"env_prefix": "SCRAPPER_"}


_yaml_values = _load_yaml() if _CONFIG_PATH.exists() else {}
settings = Settings(**_yaml_values)
