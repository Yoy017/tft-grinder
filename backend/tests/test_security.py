"""Security regression tests for SSRF, token exfiltration, secret masking, and path safety."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.database import init_db
from app.models import AnalysisSettings, validate_safe_ollama_url, validate_safe_replays_dir
from app.services.riot_client import fetch_latest_tft_match


def test_ollama_url_blocks_ssrf_targets() -> None:
    assert validate_safe_ollama_url("http://localhost:11434") == "http://localhost:11434"
    assert (
        validate_safe_ollama_url("http://host.docker.internal:11434/")
        == "http://host.docker.internal:11434"
    )
    assert validate_safe_ollama_url("http://127.0.0.1:11434") == "http://127.0.0.1:11434"

    for bad_url in (
        "http://169.254.169.254/latest/meta-data",
        "https://evil.example.com",
        "file:///etc/passwd",
        "http://user:pass@localhost:11434",
    ):
        with pytest.raises((ValueError, ValidationError)):
            AnalysisSettings(ollama_url=bad_url)


def test_riot_region_is_strictly_allowlisted() -> None:
    with pytest.raises(ValidationError):
        AnalysisSettings(riot_region="attacker.example.com#")  # type: ignore[arg-type]

    with pytest.raises(ValueError):
        asyncio.run(fetch_latest_tft_match("Player#EUW", "attacker.example.com#", "RGAPI-fake"))


def test_replays_dir_rejects_traversal_and_system_roots() -> None:
    assert validate_safe_replays_dir("/replays-tftacademy") == "/replays-tftacademy"
    for bad_path in ("/", "/etc", "/etc/passwd", "/proc", "../secret", "C:/Windows/System32"):
        with pytest.raises((ValueError, ValidationError)):
            AnalysisSettings(replays_dir=bad_path)


def test_sqlite_stored_riot_key_is_masked_and_preserved(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "sec.db", seed_demo=False)
    db.save_settings(AnalysisSettings(riot_api_key="RGAPI-sqlite-secret"))

    # Never exposed to browser UI
    masked = db.get_settings(include_secrets=False)
    assert masked.riot_api_key == ""

    # Saving unrelated setting with empty masked field preserves the key
    masked.deep_analysis = True
    db.save_settings(masked)
    full = db.get_settings(include_secrets=True)
    assert full.deep_analysis is True
    assert full.riot_api_key == "RGAPI-sqlite-secret"
