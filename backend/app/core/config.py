"""Application configuration loaded safely from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BASE_DIR.parent
IS_VERCEL = bool(os.environ.get("VERCEL"))


class Settings(BaseSettings):
    """Central settings for Bill Wakeel backend."""

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Bill Wakeel API"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "production" if IS_VERCEL else "development"

    # AI / Gemini
    GEMINI_API_KEY: str = Field(default="")
    GEMINI_MODEL: str = Field(default="gemini-2.5-flash")

    # Database (uses /tmp on Vercel serverless unless PostgreSQL DATABASE_URL is set)
    DATABASE_URL: str = Field(
        default=(
            "sqlite:////tmp/bill_wakeel.db"
            if IS_VERCEL
            else f"sqlite:///{(BASE_DIR / 'data' / 'bill_wakeel.db').as_posix()}"
        )
    )

    # Security
    SECRET_KEY: str = Field(default="dev-insecure-change-in-production")
    ADMIN_REVIEW_TOKEN: str = Field(default="dev-admin-token")

    # URLs & CORS
    BACKEND_URL: str = Field(default="http://localhost:8000")
    FRONTEND_URL: str = Field(default="http://localhost:3000")
    ALLOWED_ORIGINS: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000"
    )

    # Storage (Vercel serverless filesystem is read-only outside /tmp)
    STORAGE_BACKEND: str = Field(default="local")
    LOCAL_STORAGE_PATH: str = Field(
        default="/tmp/bill_wakeel_storage" if IS_VERCEL else str(BASE_DIR / "storage")
    )
    MAX_UPLOAD_SIZE_MB: int = Field(default=4 if IS_VERCEL else 10)

    # Optional OCR / Speech
    TESSERACT_CMD: str = Field(default="")
    SPEECH_API_KEY: str = Field(default="")

    # Background Regulatory Scheduler (disabled on serverless Vercel functions)
    ENABLE_REGULATORY_SCHEDULER: bool = Field(default=not IS_VERCEL)
    REGULATORY_CHECK_INTERVAL_MINUTES: int = Field(default=360)

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def gemini_configured(self) -> bool:
        key = (self.GEMINI_API_KEY or "").strip()
        return bool(key) and key != "your_gemini_api_key_here"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    return Settings()
