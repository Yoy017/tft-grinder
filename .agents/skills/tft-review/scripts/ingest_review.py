#!/usr/bin/env python3
"""Validate a structured JSON game review, register AI-discovered labels, and upsert into SQLite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "backend"))

from app.database import init_db  # noqa: E402
from app.models import ReviewPayload  # noqa: E402
from app.services.analytics import compute_recurrence_summary  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and ingest a TFT review JSON into SQLite.")
    parser.add_argument("--game-id", required=True, help="Target game ID in SQLite.")
    parser.add_argument("--review-file", required=True, help="Path to review.json file.")
    parser.add_argument("--placement", type=int, default=None, help="Optional final placement (1-8).")
    parser.add_argument("--comp-name", type=str, default=None, help="Optional final composition name.")
    args = parser.parse_args()

    review_path = Path(args.review_file)
    if not review_path.exists():
        print(f"ERROR: Review file not found: {review_path}", file=sys.stderr)
        return 1

    raw = json.loads(review_path.read_text(encoding="utf-8"))
    review = ReviewPayload.model_validate(raw)

    db = init_db(seed_demo=False)
    existing_before = set(db.get_taxonomy_map().keys())
    updated = db.save_review(
        game_id=args.game_id,
        review=review,
        placement=args.placement,
        comp_name=args.comp_name,
    )
    if not updated:
        print(f"ERROR: Game '{args.game_id}' not found in SQLite.", file=sys.stderr)
        return 1

    taxonomy_after = db.get_taxonomy_map()
    newly_discovered = sorted(set(taxonomy_after.keys()) - existing_before)

    settings = db.get_settings()
    recurrence = compute_recurrence_summary(db.list_games(), settings, taxonomy=taxonomy_after)
    print(
        json.dumps(
            {
                "ingested": True,
                "game_id": updated.id,
                "overall_score": review.overall_score,
                "estimated_lp_lost": review.estimated_lp_lost,
                "mistakes_recorded": len(review.normalized_mistakes()),
                "newly_discovered_labels": newly_discovered,
                "discipline_index": recurrence.discipline_index,
                "discipline_grade": recurrence.discipline_grade,
                "active_blocking_alerts": [
                    f"{a.tag} (x{a.count_in_window}, streak={a.current_streak})"
                    for a in recurrence.active_alerts
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
