"""Application configuration loaded from environment variables."""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Typed runtime settings with safe defaults."""

    def __init__(self) -> None:
        self.anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "").strip()
        self.claude_model: str = os.getenv("CLAUDE_MODEL", "").strip()
        self.max_upload_size_mb: float = float(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
        self.max_upload_size_bytes: int = int(self.max_upload_size_mb * 1024 * 1024)
        self.max_image_pixels: int = int(os.getenv("MAX_IMAGE_PIXELS", "25000000"))  # 25 MP
        self.max_image_dimension: int = int(os.getenv("MAX_IMAGE_DIMENSION", "8192"))
        self.frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:3000").strip()
        self.rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "20"))
        self.anthropic_timeout_seconds: float = float(
            os.getenv("ANTHROPIC_TIMEOUT_SECONDS", "60")
        )
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()

    @property
    def cors_origins(self) -> list[str]:
        raw = self.frontend_url
        origins = [o.strip().rstrip("/") for o in raw.split(",") if o.strip()]
        return origins or ["http://localhost:3000"]

    def validate_ai_config(self) -> None:
        if not self.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not configured")
        if not self.claude_model:
            raise RuntimeError("CLAUDE_MODEL is not configured")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


@lru_cache(maxsize=1)
def get_anthropic_client() -> Anthropic:
    """Lazily create the Anthropic client so imports work even without a key."""
    settings = get_settings()
    settings.validate_ai_config()
    return Anthropic(
        api_key=settings.anthropic_api_key,
        timeout=settings.anthropic_timeout_seconds,
        max_retries=2,
    )


def configure_logging() -> None:
    settings = get_settings()
    level = getattr(logging, settings.log_level, logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


# Backwards-compatible module-level attributes for existing imports/tests.
settings = get_settings()
MODEL = settings.claude_model
