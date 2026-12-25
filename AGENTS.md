# AGENTS.md — TFT War Room (Diamond -> Challenger Review Agent Instructions)

This file enables **any** IDE coding agent (Antigravity, GitHub Copilot Agent, Cursor, Claude Code, Gemini CLI) to run the exact same TFT Game Review workflow.

## Primary Workflow: Reviewing a TFT `.mp4` Replay

When the user asks to analyze a TFT game (e.g. "Analyse ma dernière game", "Review replay X"):

1. **Read the full runbook**: `.agents/skills/tft-review/SKILL.md`
2. **Read the strict coaching rubric & taxonomy**:
   - `.agents/skills/tft-review/references/rubric.md`
   - `.agents/skills/tft-review/references/error_taxonomy.md`
   - `.agents/skills/tft-review/references/review_schema.json`
3. **Prepare the game extraction pack** (respects `settings` in SQLite, including `deep_analysis` and Riot API config):
   ```bash
   python3 .agents/skills/tft-review/scripts/prepare_game.py --latest
   ```
   (Or `--game-id <id>` / `--video replays/<file>.mp4`.)
4. **Inspect the generated contact sheets & keyframes** in `data/games/<game_id>/` along with `extraction.json` and `prompt.md`.
5. **Produce a strict, punitive Diamond -> Challenger JSON review** strictly matching `review_schema.json`.
6. **Validate & ingest into the War Room SQLite database**:
   ```bash
   python3 .agents/skills/tft-review/scripts/ingest_review.py --game-id <game_id> --review-file data/games/<game_id>/review.json
   ```

## Engineering Conventions

- **Backend**: Python 3.12+, FastAPI, Pydantic v2, SQLite (`backend/app/`). Keep services pure and testable; gracefully degrade if `ffmpeg`, `cv2`, or `pytesseract` are unavailable outside the Dev Container.
- **Frontend**: React + TypeScript + Vite + TailwindCSS (`frontend/src/`). Single-page War Room layout — keep UX consolidated without unnecessary multi-page routes.
- **Tests**: Run `make test` after backend changes and `cd frontend && npm run build` after frontend changes.
