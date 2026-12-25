"""Multi-game recurrence and discipline analytics router."""

from __future__ import annotations

from fastapi import APIRouter, Request

from app.database import Database
from app.models import RecurrenceSummary
from app.services.analytics import compute_recurrence_summary

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/recurrences", response_model=RecurrenceSummary)
def get_recurrence_summary(request: Request, include_demo: bool = True) -> RecurrenceSummary:
    db: Database = request.app.state.db
    settings = db.get_settings()
    games = db.list_games(include_demo=include_demo)
    return compute_recurrence_summary(games, settings, taxonomy=db.get_taxonomy_map())
