"""Unit tests for the punitive multi-game recurrence & Discipline Index engine."""

from __future__ import annotations

from pathlib import Path

from app.database import init_db
from app.models import AnalysisSettings
from app.services.analytics import compute_recurrence_summary


def test_demo_seed_triggers_blocking_recurrence_alerts(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "test.db", seed_demo=True)
    settings = AnalysisSettings(
        strictness="ruthless",
        recurrence_window_games=5,
        recurrence_alert_threshold=2,
    )
    summary = compute_recurrence_summary(db.list_games(), settings)

    assert summary.total_games_reviewed == 3
    assert summary.total_lp_burned_window == 28 + 36 + 22
    assert summary.discipline_index < 45
    assert summary.discipline_grade == "CRITICAL_DEBT"

    # NO_SCOUT_STAGE4 appears in all 3 demo games consecutively
    by_tag = {e.tag: e for e in summary.recurring_errors}
    assert "NO_SCOUT_STAGE4" in by_tag
    no_scout = by_tag["NO_SCOUT_STAGE4"]
    assert no_scout.status == "BLOCKING"
    assert no_scout.current_streak == 3
    assert no_scout.count_in_window == 3

    # Active alerts must include NO_SCOUT_STAGE4 and CARRY_EXPOSED
    alert_tags = {a.tag for a in summary.active_alerts}
    assert "NO_SCOUT_STAGE4" in alert_tags
    assert "CARRY_EXPOSED" in alert_tags
    assert "AUGMENT_GREED_LOW_HP" in alert_tags


def test_strictness_impacts_discipline_index(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "test.db", seed_demo=True)
    games = db.list_games()

    ruthless = compute_recurrence_summary(games, AnalysisSettings(strictness="ruthless"))
    strict = compute_recurrence_summary(games, AnalysisSettings(strictness="strict"))

    assert ruthless.discipline_index <= strict.discipline_index
