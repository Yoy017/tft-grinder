---
name: tft-review
description: >-
  Runs a strict Diamond-to-Challenger Teamfight Tactics (TFT) Game Review on an
  extracted .mp4 replay, inspects keyframes and contact sheets, scores turning
  points, augments, positioning and scouting, and ingests the validated review
  into the TFT War Room SQLite database. Use when the user asks to analyze,
  review, or coach a TFT game or replay.
---

# TFT War Room — Diamond → Challenger Review Skill

This skill executes an uncompromising, high-elo TFT Game Review that feeds the local **TFT War Room** React dashboard and multi-game recurrence tracker.

## Procedure

### 1. Read Settings & Prepare the Extraction Pack
Run the preparation helper script (automatically reads `settings` from SQLite, including the `deep_analysis` flag, strictness, HUD profile, and optional Riot API enrichment):

```bash
python3 .agents/skills/tft-review/scripts/prepare_game.py --latest
```

- To target a specific game ID: `--game-id <game_id>`
- To ingest a brand-new `.mp4` from `replays/`: `--video replays/<filename>.mp4`

The script outputs the path to `data/games/<game_id>/`:
- `prompt.md` (already customized with the player's current recurrence debts & settings)
- `extraction.json` (timestamps, detected scouting switches by stage, frame list)
- `sheets/*.jpg` (compact annotated contact sheets — read these first to save quota!)
- `frames/*.jpg` (individual frames — inspect only when zoomed detail is needed in Deep Analysis mode)

### 2. Load Coaching References
Before writing the critique, read:
- [Coaching Rubric (Diamond → Challenger)](./references/rubric.md)
- [Normalized Error Taxonomy](./references/error_taxonomy.md)
- [Output JSON Schema](./references/review_schema.json)

### 3. Inspect Contact Sheets & Build the Verdict
1. Read `data/games/<game_id>/prompt.md` and `data/games/<game_id>/extraction.json`.
2. Inspect each contact sheet in `data/games/<game_id>/sheets/` using `read_file`.
   - If `deep_analysis` is `true` in settings, also inspect the critical Stage 4–6 frames in `frames/` for exact hex positioning and augment rerolls.
3. Apply the **Diamond → Challenger** ruthless standard:
   - Never flatter or soften avoidable mistakes.
   - Explicitly call out any **recurring error tag** listed in `prompt.md`.
   - **Adaptive precision labeling**: reuse an existing tag from `prompt.md` / [error_taxonomy.md](./references/error_taxonomy.md) *only* when it matches the exact root cause. Never force an overly broad or inaccurate bucket — if a specific Diamond → Challenger mistake is missing or needs a finer sub-label, declare it in `discovered_labels` (with optional `parent_tag`) and it will be persisted automatically in SQLite for future games.
   - Quantify every major/critical mistake in estimated `lp_cost` and concrete Challenger alternatives.

### 4. Write, Validate & Ingest the Review
Write the structured JSON review to `data/games/<game_id>/review.json`, then validate and persist it into SQLite:

```bash
python3 .agents/skills/tft-review/scripts/ingest_review.py \
  --game-id <game_id> \
  --review-file data/games/<game_id>/review.json
```

If validation fails, fix the reported Pydantic errors and re-run `ingest_review.py` until it exits with status `0`.

### 5. Report to the User
Give a short, hard-hitting executive summary in the chat (top 3 LP leaks + any triggered `BLOCKING` recurrence streaks) and remind the user that the War Room UI (`http://localhost:5173`) is updated with clickable timestamps.
