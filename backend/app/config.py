"""Centralized filesystem paths, .env loading, and runtime configuration."""

from __future__ import annotations

import os
from pathlib import Path

# Resolve repo root whether invoked from repo root or backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
ENV_FILE = REPO_ROOT / ".env"


def load_dotenv_file(env_path: Path = ENV_FILE) -> dict[str, str]:
    """Load key=value pairs from `.env` without requiring external dependencies.

    Values already present in `os.environ` take precedence over `.env`.
    Returns the dictionary of non-empty keys parsed from `.env`.
    """
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            loaded[key] = value
            if key not in os.environ and value != "":
                os.environ[key] = value
    return loaded


def get_env_overrides() -> dict[str, str]:
    """Return current non-empty environment config values (re-reading `.env` for live edits)."""
    from_file = load_dotenv_file(ENV_FILE)
    keys = (
        "TFT_REPLAYS_DIR",
        "RIOT_ID",
        "RIOT_REGION",
        "RIOT_API_KEY",
        "OLLAMA_URL",
        "OLLAMA_MODEL",
        "TFT_SET_LABEL",
    )
    resolved: dict[str, str] = {}
    for k in keys:
        # Prefer live .env file value if edited while backend is running, else process env
        val = (from_file.get(k) or os.environ.get(k) or "").strip()
        if val:
            resolved[k] = val
    return resolved


# Load `.env` once at import time for DATA_DIR / DB_PATH etc.
load_dotenv_file(ENV_FILE)

DATA_DIR = Path(os.environ.get("TFT_DATA_DIR", REPO_ROOT / "data")).resolve()
REPLAYS_DIR = Path(os.environ.get("TFT_REPLAYS_DIR", REPO_ROOT / "replays")).resolve()
GAMES_DATA_DIR = DATA_DIR / "games"
CACHE_DIR = DATA_DIR / "cache"
DB_PATH = Path(os.environ.get("TFT_DB_PATH", DATA_DIR / "tft_war_room.db")).resolve()

SKILL_DIR = REPO_ROOT / ".agents" / "skills" / "tft-review"


def ensure_directories() -> None:
    """Create required runtime directories idempotently."""
    for path in (DATA_DIR, REPLAYS_DIR, GAMES_DATA_DIR, CACHE_DIR):
        path.mkdir(parents=True, exist_ok=True)
