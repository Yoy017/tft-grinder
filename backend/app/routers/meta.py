"""TFT Set metadata (CommunityDragon) and adaptive error taxonomy endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from app.database import Database
from app.models import ErrorDefinition
from app.services.set_data import ensure_latest_set_metadata, refresh_set_metadata

router = APIRouter(prefix="/api/meta", tags=["meta"])


class MergeLabelsRequest(BaseModel):
    source_tag: str
    target_tag: str


@router.get("/taxonomy", response_model=list[ErrorDefinition])
def get_error_taxonomy(request: Request) -> list[ErrorDefinition]:
    db: Database = request.app.state.db
    return db.list_taxonomy()


@router.post("/taxonomy", response_model=ErrorDefinition)
def create_custom_label(request: Request, payload: ErrorDefinition) -> ErrorDefinition:
    db: Database = request.app.state.db
    custom = payload.model_copy(update={"is_custom": True, "origin": "user"})
    return db.upsert_taxonomy_label(custom)


@router.post("/taxonomy/merge")
def merge_labels(request: Request, payload: MergeLabelsRequest) -> dict[str, Any]:
    db: Database = request.app.state.db
    try:
        migrated = db.merge_taxonomy_labels(payload.source_tag, payload.target_tag)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "merged": True,
        "source_tag": payload.source_tag,
        "target_tag": payload.target_tag,
        "mistakes_migrated": migrated,
    }


@router.delete("/taxonomy/{tag}")
def delete_custom_label(request: Request, tag: str) -> dict[str, Any]:
    db: Database = request.app.state.db
    deleted = db.delete_custom_label(tag)
    if not deleted:
        raise HTTPException(
            status_code=400,
            detail="Impossible de supprimer un label intégré ou inexistant.",
        )
    return {"deleted": True, "tag": tag}


@router.get("/set")
async def get_set_metadata(request: Request) -> dict[str, Any]:
    db: Database = request.app.state.db
    settings = db.get_settings()
    return await ensure_latest_set_metadata(settings.game_language)


@router.post("/set/refresh")
async def refresh_set(request: Request) -> dict[str, Any]:
    db: Database = request.app.state.db
    settings = db.get_settings()
    try:
        return await refresh_set_metadata(settings.game_language)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Impossible de synchroniser CommunityDragon : {exc}",
        ) from exc
