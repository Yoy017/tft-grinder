"""Unit tests for SQLite persistence of games, settings, HUD profiles, and review ingestion."""

from __future__ import annotations

from pathlib import Path

from app.database import init_db
from app.models import (
    AnalysisSettings,
    ErrorDefinition,
    GameRecord,
    HudProfile,
    PillarScores,
    ReviewPayload,
    RoiRect,
    TurningPoint,
)
from app.services.analytics import compute_recurrence_summary
from app.services.prompt_builder import build_review_prompt


def test_settings_and_hud_profile_roundtrip(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "test.db", seed_demo=False)
    updated = AnalysisSettings(
        deep_analysis=True,
        strictness="ruthless",
        recurrence_alert_threshold=3,
        ai_engine="ollama",
        ollama_model="qwen2.5vl:7b",
        riot_id="Player#EUW",
    )
    db.save_settings(updated)
    loaded = db.get_settings()
    assert loaded.deep_analysis is True
    assert loaded.recurrence_alert_threshold == 3
    assert loaded.ai_engine == "ollama"
    assert loaded.riot_id == "Player#EUW"

    hud = HudProfile(
        id="ultrawide_1440p",
        name="1440p Custom Overlay",
        stage_bar=RoiRect(x=0.41, y=0.01, w=0.18, h=0.05),
    )
    db.save_hud_profile(hud)
    loaded_hud = db.get_hud_profile("ultrawide_1440p")
    assert loaded_hud.name == "1440p Custom Overlay"
    assert loaded_hud.stage_bar.x == 0.41


def test_review_ingestion_syncs_mistakes(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "test.db", seed_demo=False)
    game = GameRecord(
        id="game-unit-1",
        title="Unit Test Game",
        created_at="2026-12-25T10:00:00+00:00",
        played_at="2026-12-25T10:00:00+00:00",
    )
    db.upsert_game(game)

    review = ReviewPayload(
        analysis_mode="deep",
        analyzer="antigravity",
        overall_score=5.0,
        estimated_lp_lost=24,
        estimated_placements_lost=1.5,
        summary_verdict="Rolldown trop tardif.",
        pillar_scores=PillarScores(
            turning_points=4.5, augments=6.0, positioning=5.0, scouting=3.0, tempo_eco=5.5
        ),
        turning_points=[
            TurningPoint(
                id="tp1",
                timestamp_sec=1100,
                stage="4-2",
                title="Rolldown raté",
                severity="CRITICAL",
                error_tag="MISSED_ROLLDOWN_WINDOW",
                what_happened="Roll en 4-5 au lieu de 4-2",
                consequence="-28 HP",
                challenger_play="Roll à 0 en 4-2",
                lp_cost=18,
            )
        ],
    )
    saved = db.save_review("game-unit-1", review, placement=6, comp_name="Flex AD")
    assert saved is not None
    assert saved.status == "reviewed"
    assert saved.placement == 6
    assert saved.review is not None
    assert len(saved.review.mistakes) == 1
    assert saved.review.mistakes[0].error_tag == "MISSED_ROLLDOWN_WINDOW"


def test_dynamic_ai_label_discovery_and_merge(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "test.db", seed_demo=False)
    g1 = GameRecord(
        id="game-dyn-1",
        title="Game Discovery 1",
        created_at="2026-12-25T11:00:00+00:00",
        played_at="2026-12-25T11:00:00+00:00",
    )
    db.upsert_game(g1)

    review = ReviewPayload(
        analysis_mode="deep",
        analyzer="antigravity",
        overall_score=5.5,
        estimated_lp_lost=18,
        estimated_placements_lost=1.0,
        summary_verdict="Carrousel mal priorisé en 2-4.",
        pillar_scores=PillarScores(
            turning_points=5.5, augments=6.5, positioning=6.0, scouting=5.5, tempo_eco=4.5
        ),
        discovered_labels=[
            ErrorDefinition(
                tag="carousel_greed_over_component",
                label="Greed d'unité au carrousel au lieu du composant clé",
                category="tempo_eco",
                default_severity="MAJOR",
                description="Prendre une unité +1g au lieu du composant qui débloque un slam immédiat.",
                recommendation="Stage 2-3 : privilégie toujours le composant clé au carrousel.",
                parent_tag="ITEM_SLAMS_LATE",
            )
        ],
        turning_points=[
            TurningPoint(
                id="tp-dyn",
                timestamp_sec=320,
                stage="2-4",
                title="Greed d'unité au carrousel 2-4",
                severity="MAJOR",
                error_tag="carousel_greed_over_component",
                what_happened="Tu prends un 3-cost sans synergie au lieu de la Baguette pour slam Morello.",
                consequence="Tu perds 2-5 et 2-6 et casses ta win streak.",
                challenger_play="Prendre le composant clé pour slam immédiat et garder la streak.",
                lp_cost=10,
            )
        ],
    )
    db.save_review("game-dyn-1", review)

    tax = db.get_taxonomy_map()
    assert "CAROUSEL_GREED_OVER_COMPONENT" in tax
    discovered = tax["CAROUSEL_GREED_OVER_COMPONENT"]
    assert discovered.is_custom is True
    assert discovered.origin == "ai_discovered"
    assert discovered.parent_tag == "ITEM_SLAMS_LATE"

    # Verify recurrence analytics & future prompt pick up the discovered label automatically
    settings = db.get_settings()
    rec = compute_recurrence_summary(db.list_games(), settings, taxonomy=tax)
    by_tag = {e.tag: e for e in rec.recurring_errors}
    assert "CAROUSEL_GREED_OVER_COMPONENT" in by_tag
    assert by_tag["CAROUSEL_GREED_OVER_COMPONENT"].origin == "ai_discovered"
    assert by_tag["CAROUSEL_GREED_OVER_COMPONENT"].parent_tag == "ITEM_SLAMS_LATE"

    next_prompt = build_review_prompt(db.list_games()[0], settings, rec, taxonomy=tax)
    assert "CAROUSEL_GREED_OVER_COMPONENT" in next_prompt

    # Verify merging into canonical parent migrates historical mistakes & removes custom duplicate
    migrated = db.merge_taxonomy_labels("CAROUSEL_GREED_OVER_COMPONENT", "ITEM_SLAMS_LATE")
    assert migrated == 1
    assert "CAROUSEL_GREED_OVER_COMPONENT" not in db.get_taxonomy_map()
    reloaded = db.get_game("game-dyn-1")
    assert reloaded and reloaded.review
    assert reloaded.review.turning_points[0].error_tag == "ITEM_SLAMS_LATE"


def test_dotenv_overrides_and_secret_masking(tmp_path: Path, monkeypatch=None) -> None:
    import os
    from app import config as cfg

    env_file = tmp_path / ".env"
    replays_root = tmp_path / "TFTAcademy"
    nested = replays_root / "2026-12-25_Match01"
    nested.mkdir(parents=True)
    (nested / "video.mp4").write_bytes(b"fake-mp4")

    env_file.write_text(
        f"RIOT_ID=Player#EUW\nRIOT_REGION=europe\nRIOT_API_KEY=RGAPI-secret-123\nTFT_REPLAYS_DIR={replays_root}\n",
        encoding="utf-8",
    )
    old_env_file = cfg.ENV_FILE
    old_vals = {
        k: os.environ.pop(k, None)
        for k in ("RIOT_ID", "RIOT_REGION", "RIOT_API_KEY", "TFT_REPLAYS_DIR")
    }
    try:
        cfg.ENV_FILE = env_file
        db = init_db(db_path=tmp_path / "env_test.db", seed_demo=False)

        full = db.get_settings(include_secrets=True)
        assert full.riot_id == "Player#EUW"
        assert full.riot_api_key == "RGAPI-secret-123"
        assert full.replays_dir == str(replays_root)
        assert full.env_sources.get("riot_api_key") is True
        assert full.env_sources.get("replays_dir") is True

        masked = db.get_settings(include_secrets=False)
        assert masked.riot_id == "Player#EUW"
        assert masked.riot_api_key == ""
        assert masked.replays_dir == str(replays_root)
        assert masked.env_sources.get("riot_api_key") is True
        assert masked.env_sources.get("replays_dir") is True
    finally:
        cfg.ENV_FILE = old_env_file
        for k, v in old_vals.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
