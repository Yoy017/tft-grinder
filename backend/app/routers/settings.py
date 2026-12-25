"""Settings, HUD calibration profiles, and Ollama health check router."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from app.database import Database
from app.models import AnalysisSettings, HudProfile
from app.services.ollama_analyzer import check_ollama_health

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=AnalysisSettings)
def get_settings(request: Request) -> AnalysisSettings:
    db: Database = request.app.state.db
    # Mask .env API key when returning to browser UI; backend reads full secret internally
    return db.get_settings(include_secrets=False)


@router.put("", response_model=AnalysisSettings)
def update_settings(request: Request, payload: AnalysisSettings) -> AnalysisSettings:
    db: Database = request.app.state.db
    db.save_settings(payload)
    return db.get_settings(include_secrets=False)


@router.get("/hud-profiles", response_model=list[HudProfile])
def list_hud_profiles(request: Request) -> list[HudProfile]:
    db: Database = request.app.state.db
    return db.list_hud_profiles()


@router.put("/hud-profiles", response_model=HudProfile)
def save_hud_profile(request: Request, payload: HudProfile) -> HudProfile:
    db: Database = request.app.state.db
    return db.save_hud_profile(payload)


@router.get("/ollama-status")
async def ollama_status(request: Request) -> dict[str, Any]:
    db: Database = request.app.state.db
    settings = db.get_settings()
    return await check_ollama_health(settings.ollama_url)
