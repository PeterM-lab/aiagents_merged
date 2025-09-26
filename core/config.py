from __future__ import annotations
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env")


def _csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [x.strip() for x in value.split(",") if x.strip()]


def _bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(value: str | None, default: int) -> int:
    try:
        return int(value) if value is not None else default
    except ValueError:
        return default


class Settings:
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = _int(os.getenv("API_PORT"), 8000)
    API_RELOAD: bool = _bool(os.getenv("API_RELOAD"), False)
    CORS_ORIGINS: list[str] = _csv(os.getenv("CORS_ORIGINS", ""))

    RAG_ENABLED: bool = _bool(os.getenv("RAG_ENABLED"), False)

    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    TELEGA_TOKEN: str = os.getenv("TELEGA_TOKEN", "")
    API_URL: str = os.getenv("API_URL", f"http://127.0.0.1:{API_PORT}")

settings = Settings()
