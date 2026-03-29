from __future__ import annotations

import os
from pathlib import Path
from functools import lru_cache
from typing import Any

import yaml
from pydantic_settings import BaseSettings


BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://sentineleval:sentineleval@db:5432/sentineleval"
    redis_url: str = "redis://redis:6379/0"

    openai_api_key: str = ""
    azure_api_key: str = ""
    azure_api_base: str = ""
    azure_api_version: str = "2024-02-01"
    anthropic_api_key: str = ""
    ollama_api_base: str = "http://ollama:11434"

    app_env: str = "development"
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    judge_model: str = "gpt-4o"
    judge_provider: str = "openai"

    model_config = {"env_file": str(PROJECT_ROOT / ".env"), "extra": "ignore"}

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


def load_providers_config() -> dict[str, Any]:
    config_path = BASE_DIR / "config" / "providers.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)
