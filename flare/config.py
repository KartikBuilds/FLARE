"""Configuration from environment variables, validated at startup (README §8 Phase 1).

Every value is checked. An invalid value stops startup with a message that names
the variable. Nothing here is a secret; local-first needs no credentials.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from flare.errors import FlareError
from flare.source import MAX_BYTES, MAX_LINES

_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")


class ConfigError(FlareError):
    def __init__(self, message: str) -> None:
        super().__init__("CONFIG_INVALID", message)


@dataclass(frozen=True)
class Settings:
    max_bytes: int
    max_lines: int
    scan_timeout_s: float
    log_level: str
    max_memory_mb: int = 2048
    max_concurrent_scans: int = 2
    db_path: Path = Path.home() / ".flare" / "flare.db"
    sandbox_mode: str = "strict"


def _int(env: Mapping[str, str], key: str, default: int, lo: int, hi: int) -> int:
    raw = env.get(key)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ConfigError(f"{key} must be an integer.") from None
    if not lo <= value <= hi:
        raise ConfigError(f"{key} must be between {lo} and {hi}.")
    return value


def _float(env: Mapping[str, str], key: str, default: float, lo: float, hi: float) -> float:
    raw = env.get(key)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError:
        raise ConfigError(f"{key} must be a number.") from None
    if not lo <= value <= hi:
        raise ConfigError(f"{key} must be between {lo:g} and {hi:g}.")
    return value


def _db_path(env: Mapping[str, str]) -> Path:
    raw = env.get("FLARE_DB_PATH")
    if raw is None:
        return Path.home() / ".flare" / "flare.db"
    if not raw.strip():
        raise ConfigError("FLARE_DB_PATH must not be empty.")
    return Path(raw).expanduser()


def _sandbox_mode(env: Mapping[str, str]) -> str:
    mode = env.get("FLARE_SANDBOX_MODE", "strict").lower()
    if mode not in ("strict", "permissive"):
        raise ConfigError("FLARE_SANDBOX_MODE must be strict or permissive.")
    return mode


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    env = os.environ if env is None else env
    level = env.get("FLARE_LOG_LEVEL", "INFO").upper()
    if level not in _LOG_LEVELS:
        raise ConfigError(f"FLARE_LOG_LEVEL must be one of {', '.join(_LOG_LEVELS)}.")
    return Settings(
        max_bytes=_int(env, "FLARE_MAX_BYTES", MAX_BYTES, 1, MAX_BYTES),
        max_lines=_int(env, "FLARE_MAX_LINES", MAX_LINES, 1, MAX_LINES),
        scan_timeout_s=_float(env, "FLARE_SCAN_TIMEOUT_S", 30.0, 1.0, 300.0),
        log_level=level,
        max_memory_mb=_int(env, "FLARE_MAX_MEMORY_MB", 2048, 64, 16384),
        max_concurrent_scans=_int(env, "FLARE_MAX_CONCURRENT_SCANS", 2, 1, 8),
        db_path=_db_path(env),
        sandbox_mode=_sandbox_mode(env),
    )
