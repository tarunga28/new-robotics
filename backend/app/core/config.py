"""Central environment-based configuration for the VISION-X backend."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigurationError(ValueError):
    """Raised when an application configuration value is invalid."""


def _parse_int(name: str, default: int, *, min_value: int = 1, max_value: int = 65535) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw.strip())
    except ValueError as exc:
        raise ConfigurationError(f"Environment variable {name} must be an integer, got {raw!r}.") from exc
    if not (min_value <= value <= max_value):
        raise ConfigurationError(
            f"Environment variable {name} must be between {min_value} and {max_value}, got {value}."
        )
    return value


def _parse_origins(raw: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    if raw is None or raw.strip() == "":
        return default
    origins = tuple(origin.strip() for origin in raw.split(",") if origin.strip())
    if not origins:
        raise ConfigurationError("Allowed frontend origins cannot be empty.")
    return origins


def _parse_api_prefix(raw: str | None, default: str) -> str:
    value = default if raw is None or raw.strip() == "" else raw.strip()
    if not value.startswith("/"):
        raise ConfigurationError(f"API_PREFIX must start with '/', got {value!r}.")
    return value.rstrip("/") or "/"


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    app_name: str
    app_version: str
    app_env: str
    api_prefix: str
    backend_port: int
    allowed_origins: tuple[str, ...]
    database_path: Path

    @classmethod
    def from_env(cls) -> "Settings":
        """Build and validate settings from the current process environment."""
        app_name = os.getenv("APP_NAME", "VISION-X").strip() or "VISION-X"
        app_version = os.getenv("APP_VERSION", "0.1.0").strip() or "0.1.0"
        app_env = os.getenv("APP_ENV", "development").strip() or "development"
        api_prefix = _parse_api_prefix(os.getenv("API_PREFIX"), "/api/v1")
        backend_port = _parse_int("BACKEND_PORT", 8000)

        default_origins = ("http://localhost:3000", "http://127.0.0.1:3000")
        raw_origins = os.getenv("ALLOWED_ORIGINS") or os.getenv("FRONTEND_ORIGIN")
        allowed_origins = _parse_origins(raw_origins, default_origins)
        repo_root = Path(__file__).resolve().parents[3]
        raw_database_path = os.getenv("DATABASE_PATH", "backend/data/vision_x.sqlite3").strip()
        database_path = Path(raw_database_path).expanduser()
        if not database_path.is_absolute():
            database_path = repo_root / database_path
        database_path = database_path.resolve()

        return cls(
            app_name=app_name,
            app_version=app_version,
            app_env=app_env,
            api_prefix=api_prefix,
            backend_port=backend_port,
            allowed_origins=allowed_origins,
            database_path=database_path,
        )


settings = Settings.from_env()
