#!/usr/bin/env python3
"""Prepare a TFT replay for agent review: extract keyframes/sheets, build prompt.md, print paths."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.config import GAMES_DATA_DIR  # noqa: E402
from app.database import init_db  # noqa: E402
from app.models import GameRecord  # noqa: E402
from app.services.analytics import compute_recurrence_summary  # noqa: E402
from app.services.prompt_builder import build_review_prompt  # noqa: E402
from app.services.riot_client import fetch_latest_tft_match  # noqa: E402
from app.services.set_data import ensure_latest_set_metadata, get_active_set_info  # noqa: E402
from app.services.video_extractor import extract_game_video  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare a TFT .mp4 game pack for agent review.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--latest", action="store_true", help="Use the latest non-demo game in DB (or newest .mp4 in replays/).")
    group.add_argument("--game-id", help="Existing game ID in SQLite.")
    group.add_argument("--video", help="Path to a .mp4 file to register and extract.")
    parser.add_argument("--force-extract", action="store_true", help="Re-run video extraction even if already extracted.")
    args = parser.parse_args()

    db = init_db(seed_demo=True)
    settings = db.get_settings()
    asyncio.run(ensure_latest_set_metadata(settings.game_language))
    active_set, active_patch = get_active_set_info(settings.game_language)
    game: GameRecord | None = None

    if args.game_id:
        game = db.get_game(args.game_id)
        if not game:
            print(f"ERROR: Game '{args.game_id}' not found in SQLite.", file=sys.stderr)
            return 1
    elif args.video:
        video_path = Path(args.video).resolve()
        if not video_path.exists():
            print(f"ERROR: Video file not found: {video_path}", file=sys.stderr)
            return 1
        now = datetime.now(UTC).isoformat()
        game = GameRecord(
            id=f"game-{uuid.uuid4().hex[:10]}",
            title=video_path.stem.replace("_", " "),
            created_at=now,
            played_at=now,
            set_name=active_set,
            patch=active_patch,
            video_filename=video_path.name,
            video_path=str(video_path),
            status="uploaded",
            is_demo=False,
        )
        db.upsert_game(game)
    else:
        real_games = db.list_games(include_demo=False)
        if real_games:
            game = real_games[0]
        else:
            replays_dir = (
                Path(settings.replays_dir).expanduser().resolve()
                if settings.replays_dir.strip()
                else (REPO_ROOT / "replays")
            )
            mp4s = (
                sorted(
                    (
                        p
                        for p in replays_dir.rglob("*")
                        if p.is_file() and p.suffix.lower() in {".mp4", ".mkv", ".mov"}
                    ),
                    key=lambda p: p.stat().st_mtime,
                    reverse=True,
                )
                if replays_dir.exists()
                else []
            )
            if not mp4s:
                print(
                    f"ERROR: No real game in DB and no .mp4 file found recursively in {replays_dir}.",
                    file=sys.stderr,
                )
                return 1
            now = datetime.now(UTC).isoformat()
            vp = mp4s[0].resolve()
            game = GameRecord(
                id=f"game-{uuid.uuid4().hex[:10]}",
                title=vp.stem.replace("_", " "),
                created_at=now,
                played_at=now,
                set_name=active_set,
                patch=active_patch,
                video_filename=vp.name,
                video_path=str(vp),
                status="uploaded",
                is_demo=False,
            )
            db.upsert_game(game)

    mode = "deep" if settings.deep_analysis else "standard"
    if game.video_path and (args.force_extract or game.extraction is None or game.extraction.mode != mode):
        hud = db.get_hud_profile(settings.hud_profile_id)
        extraction = extract_game_video(
            game_id=game.id,
            video_path=Path(game.video_path),
            hud_profile=hud,
            mode=mode,
            game_language=settings.game_language,
        )
        game = db.save_extraction(game.id, extraction) or game

    if settings.riot_id and settings.riot_api_key and game.riot_match is None:
        try:
            match_data = asyncio.run(
                fetch_latest_tft_match(settings.riot_id, settings.riot_region, settings.riot_api_key)
            )
            game = (
                db.save_riot_match(
                    game.id,
                    match_data,
                    placement=match_data.get("player_placement"),
                    comp_name=match_data.get("player_comp_guess"),
                )
                or game
            )
        except Exception as exc:
            print(f"WARN: Optional Riot API enrichment skipped ({exc})", file=sys.stderr)

    taxonomy = db.get_taxonomy_map()
    recurrence = compute_recurrence_summary(db.list_games(), settings, taxonomy=taxonomy)
    prompt_text = build_review_prompt(game, settings, recurrence, taxonomy=taxonomy)

    game_dir = GAMES_DATA_DIR / game.id
    game_dir.mkdir(parents=True, exist_ok=True)
    prompt_path = game_dir / "prompt.md"
    prompt_path.write_text(prompt_text, encoding="utf-8")

    sheets = sorted(str(p) for p in (game_dir / "sheets").glob("*.jpg")) if (game_dir / "sheets").exists() else []
    print(
        json.dumps(
            {
                "game_id": game.id,
                "title": game.title,
                "mode": mode,
                "strictness": settings.strictness,
                "prompt_path": str(prompt_path),
                "extraction_path": str(game_dir / "extraction.json"),
                "contact_sheets": sheets,
                "warnings": game.extraction.warnings if game.extraction else [],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
