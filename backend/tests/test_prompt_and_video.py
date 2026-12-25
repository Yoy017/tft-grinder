"""Unit tests for prompt generation (Standard vs Deep Audit) and video utility functions."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from app.database import init_db
from app.models import AnalysisSettings, RoiRect
from app.services.analytics import compute_recurrence_summary
from app.services.prompt_builder import build_review_prompt
from app.services.set_data import _format_display_set_name, _pick_latest_standard_set
from app.services.video_extractor import (
    build_contact_sheet,
    compute_board_diff_score,
    roi_to_pixels,
)


def test_prompt_builder_reflects_deep_analysis_and_recurrences(tmp_path: Path) -> None:
    db = init_db(db_path=tmp_path / "test.db", seed_demo=True)
    games = db.list_games()

    deep_settings = AnalysisSettings(deep_analysis=True, strictness="ruthless")
    rec = compute_recurrence_summary(games, deep_settings)
    deep_prompt = build_review_prompt(games[0], deep_settings, rec)

    assert "ANALYSE AVANCÉE (DEEP CHALLENGER AUDIT)" in deep_prompt
    assert "NO_SCOUT_STAGE4" in deep_prompt
    assert "TON IMPITOYABLE" in deep_prompt

    std_settings = AnalysisSettings(deep_analysis=False, strictness="strict")
    std_prompt = build_review_prompt(games[0], std_settings, rec)
    assert "ANALYSE STANDARD" in std_prompt


def test_roi_scouting_diff_and_contact_sheet(tmp_path: Path) -> None:
    x1, y1, x2, y2 = roi_to_pixels(RoiRect(x=0.2, y=0.25, w=0.5, h=0.5), 1920, 1080)
    assert (x1, y1, x2, y2) == (384, 270, 1344, 810)

    black = np.zeros((54, 96, 3), dtype=np.uint8)
    white = np.full((54, 96, 3), 255, dtype=np.uint8)
    assert compute_board_diff_score(black, black) == 0.0
    assert compute_board_diff_score(black, white) == 1.0

    # Build a 2-tile contact sheet using Pillow
    f1 = tmp_path / "frame1.jpg"
    f2 = tmp_path / "frame2.jpg"
    Image.new("RGB", (320, 180), color=(30, 50, 90)).save(f1)
    Image.new("RGB", (320, 180), color=(140, 30, 40)).save(f2)

    out = build_contact_sheet(
        [(f1, "AUGMENT 2-1 @ 03:15"), (f2, "COMBAT 4-2 @ 18:40")],
        tmp_path / "sheet.jpg",
        cols=2,
        tile_size=(320, 180),
    )
    assert out is not None and out.exists()
    with Image.open(out) as img:
        assert img.size == (640, 210)  # 2 cols * 320, 1 row * (180 + 30 header)


def test_cdragon_latest_set_selector_picks_highest_standard_set() -> None:
    playable_25 = [{"name": f"Champ{i}", "cost": 1, "traits": ["TraitA"]} for i in range(25)]
    creeps = [{"name": "Krug", "cost": 1, "traits": []}]
    payload = {
        "setData": [
            {"number": 18, "mutator": "TFTSet18", "name": "Set10", "champions": playable_25 + creeps},
            {"number": 19, "mutator": "TFTSet19_PVE", "name": "PVE Mode", "champions": playable_25},
            {"number": 19, "mutator": "TFTSet19", "name": "Set10", "champions": playable_25 + creeps},
        ],
    }
    set_key, set_obj, available = _pick_latest_standard_set(payload)
    assert set_key == "19"
    assert set_obj["mutator"] == "TFTSet19"
    assert len(available) == 3

    # Placeholder "Set10" must be stripped from display name
    display = _format_display_set_name("19", "Set10", "16.24")
    assert "Set10" not in display
    assert "16.24" in display
