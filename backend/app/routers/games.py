"""Games CRUD, .mp4 upload/streaming, extraction, prompt pack, review import, Riot & Ollama."""

from __future__ import annotations

import re
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from app.config import GAMES_DATA_DIR, REPLAYS_DIR
from app.database import Database
from app.models import GameRecord, ReviewPayload
from app.services.analytics import compute_recurrence_summary
from app.services.ollama_analyzer import run_ollama_review
from app.services.prompt_builder import build_review_prompt
from app.services.riot_client import fetch_latest_tft_match
from app.services.set_data import ensure_latest_set_metadata, get_active_set_info
from app.services.video_extractor import extract_game_video, extract_preview_frame

router = APIRouter(prefix="/api/games", tags=["games"])

ALLOWED_VIDEO_EXTS = {".mp4", ".mkv", ".mov"}
MAX_UPLOAD_BYTES = 4 * 1024 * 1024 * 1024  # 4 GiB safety cap
RANGE_HEADER_RE = re.compile(r"^bytes=(\d*)-(\d*)$")


def _db(request: Request) -> Database:
    return request.app.state.db


class ImportReviewRequest(BaseModel):
    review: ReviewPayload
    placement: int | None = None
    comp_name: str | None = None


class ScanReplayRequest(BaseModel):
    relative_path: str | None = None
    filename: str | None = None
    title: str | None = None


def _resolve_replays_root(db: Database) -> Path:
    """Resolve the active replays directory from Settings / `.env`, falling back to `replays/`."""
    configured = db.get_settings().replays_dir.strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return REPLAYS_DIR.resolve()


@router.get("", response_model=list[GameRecord])
def list_games(request: Request, include_demo: bool = True) -> list[GameRecord]:
    return _db(request).list_games(include_demo=include_demo)


@router.get("/replays-folder")
def list_replays_folder(request: Request) -> dict[str, Any]:
    """Recursively scan the configured replays directory (incl. TFTAcademy subfolders) for videos."""
    db = _db(request)
    root = _resolve_replays_root(db)
    if not root.exists() or not root.is_dir():
        return {
            "directory": str(root),
            "exists": False,
            "count": 0,
            "files": [],
            "replays": [],
        }

    imported_paths = {
        str(Path(g.video_path).resolve())
        for g in db.list_games(include_demo=False)
        if g.video_path
    }

    exts = {".mp4", ".mkv", ".mov"}
    entries: list[dict[str, Any]] = []
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        try:
            stat = p.stat()
        except OSError:
            continue
        rel = p.relative_to(root).as_posix()
        parent_folder = p.parent.relative_to(root).as_posix() if p.parent != root else ""
        entries.append(
            {
                "relative_path": rel,
                "filename": p.name,
                "folder": parent_folder,
                "size_mb": round(stat.st_size / (1024 * 1024), 1),
                "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=UTC).isoformat(),
                "already_imported": str(p.resolve()) in imported_paths,
            }
        )

    entries.sort(key=lambda item: item["modified_at"], reverse=True)
    return {
        "directory": str(root),
        "exists": True,
        "count": len(entries),
        "files": [e["relative_path"] for e in entries],
        "replays": entries,
    }


@router.post("/upload", response_model=GameRecord)
async def upload_game_video(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(default=""),
    auto_extract: bool = Form(default=True),
) -> GameRecord:
    """Upload a TFTAcademy .mp4 replay, register the game, and optionally run local extraction."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Nom de fichier manquant.")
    ext = Path(file.filename).suffix.lower()
    if ext not in {".mp4", ".mkv", ".mov"}:
        raise HTTPException(status_code=400, detail="Format supporté : .mp4, .mkv ou .mov uniquement.")

    REPLAYS_DIR.mkdir(parents=True, exist_ok=True)
    game_id = f"game-{uuid.uuid4().hex[:10]}"
    safe_stem = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in Path(file.filename).stem)[:48]
    stored_name = f"{game_id}_{safe_stem}{ext}"
    target_path = REPLAYS_DIR / stored_name

    with target_path.open("wb") as out:
        written = 0
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            written += len(chunk)
            if written > MAX_UPLOAD_BYTES:
                out.close()
                target_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=413,
                    detail="Fichier trop volumineux (limite maximale : 4 Go).",
                )
            out.write(chunk)

    now = datetime.now(UTC).isoformat()
    db = _db(request)
    settings = db.get_settings()
    await ensure_latest_set_metadata(settings.game_language)
    set_name, patch = get_active_set_info(settings.game_language)
    game = GameRecord(
        id=game_id,
        title=title.strip() or Path(file.filename).stem.replace("_", " "),
        created_at=now,
        played_at=now,
        set_name=set_name,
        patch=patch,
        video_filename=stored_name,
        video_path=str(target_path),
        status="uploaded",
        is_demo=False,
    )
    db.upsert_game(game)

    if auto_extract:
        hud = db.get_hud_profile(settings.hud_profile_id)
        mode = "deep" if settings.deep_analysis else "standard"
        extraction = extract_game_video(
            game_id=game.id,
            video_path=target_path,
            hud_profile=hud,
            mode=mode,
            game_language=settings.game_language,
        )
        updated = db.save_extraction(game.id, extraction)
        if updated:
            return updated
    return game


@router.post("/register-local", response_model=GameRecord)
async def register_local_replay(request: Request, payload: ScanReplayRequest) -> GameRecord:
    """Register a video file inside the configured replays directory (including subfolders) without copying."""
    db = _db(request)
    root = _resolve_replays_root(db)
    rel_target = (payload.relative_path or payload.filename or "").strip()
    if not rel_target:
        raise HTTPException(status_code=400, detail="Chemin de replay manquant.")

    candidate = (root / rel_target).resolve()
    if (
        not candidate.is_relative_to(root)
        or not candidate.exists()
        or not candidate.is_file()
        or candidate.suffix.lower() not in ALLOWED_VIDEO_EXTS
    ):
        raise HTTPException(
            status_code=404,
            detail=f"Fichier vidéo introuvable dans le dossier des replays ({root}).",
        )

    settings = db.get_settings()
    await ensure_latest_set_metadata(settings.game_language)
    set_name, patch = get_active_set_info(settings.game_language)
    now = datetime.now(UTC).isoformat()
    game_id = f"game-{uuid.uuid4().hex[:10]}"

    default_title = candidate.stem
    if candidate.parent != root and candidate.stem.lower() in {"video", "replay", "recording", "game", "full"}:
        default_title = f"{candidate.parent.name} — {candidate.stem}"
    elif candidate.parent != root:
        default_title = f"{candidate.parent.name} / {candidate.stem}"

    game = GameRecord(
        id=game_id,
        title=(payload.title or default_title).replace("_", " "),
        created_at=now,
        played_at=datetime.fromtimestamp(candidate.stat().st_mtime, tz=UTC).isoformat(),
        set_name=set_name,
        patch=patch,
        video_filename=candidate.name,
        video_path=str(candidate),
        status="uploaded",
        is_demo=False,
    )
    db.upsert_game(game)

    hud = db.get_hud_profile(settings.hud_profile_id)
    extraction = extract_game_video(
        game_id=game.id,
        video_path=candidate,
        hud_profile=hud,
        mode="deep" if settings.deep_analysis else "standard",
        game_language=settings.game_language,
    )
    updated = db.save_extraction(game.id, extraction)
    return updated or game


@router.get("/{game_id}", response_model=GameRecord)
def get_game(request: Request, game_id: str) -> GameRecord:
    game = _db(request).get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game introuvable.")
    return game


@router.delete("/{game_id}")
def delete_game(request: Request, game_id: str) -> dict[str, Any]:
    db = _db(request)
    game = db.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game introuvable.")
    db.delete_game(game_id)
    game_dir = GAMES_DATA_DIR / game_id
    if game_dir.exists():
        shutil.rmtree(game_dir, ignore_errors=True)
    return {"deleted": True, "game_id": game_id}


@router.post("/{game_id}/extract", response_model=GameRecord)
def run_extraction(request: Request, game_id: str) -> GameRecord:
    db = _db(request)
    game = db.get_game(game_id)
    if not game or not game.video_path:
        raise HTTPException(status_code=400, detail="Aucune vidéo .mp4 associée à cette game.")

    settings = db.get_settings()
    hud = db.get_hud_profile(settings.hud_profile_id)
    extraction = extract_game_video(
        game_id=game.id,
        video_path=Path(game.video_path),
        hud_profile=hud,
        mode="deep" if settings.deep_analysis else "standard",
        game_language=settings.game_language,
    )
    updated = db.save_extraction(game.id, extraction)
    assert updated is not None
    return updated


@router.post("/{game_id}/enrich-riot", response_model=GameRecord)
async def enrich_with_riot(request: Request, game_id: str) -> GameRecord:
    db = _db(request)
    game = db.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game introuvable.")
    settings = db.get_settings()
    try:
        match_data = await fetch_latest_tft_match(
            riot_id=settings.riot_id,
            region=settings.riot_region,
            api_key=settings.riot_api_key,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Erreur API Riot : {exc}") from exc

    updated = db.save_riot_match(
        game_id=game.id,
        match_data=match_data,
        placement=match_data.get("player_placement"),
        comp_name=match_data.get("player_comp_guess"),
    )
    assert updated is not None
    return updated


@router.get("/{game_id}/prompt-pack")
def get_prompt_pack(request: Request, game_id: str) -> dict[str, Any]:
    """Return the universal copy-paste prompt + contact sheet links for ANY AI provider."""
    db = _db(request)
    game = db.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game introuvable.")

    settings = db.get_settings()
    taxonomy = db.get_taxonomy_map()
    recurrence = compute_recurrence_summary(db.list_games(), settings, taxonomy=taxonomy)
    prompt_text = build_review_prompt(game, settings, recurrence, taxonomy=taxonomy)

    game_dir = GAMES_DATA_DIR / game.id
    game_dir.mkdir(parents=True, exist_ok=True)
    (game_dir / "prompt.md").write_text(prompt_text, encoding="utf-8")

    return {
        "game_id": game.id,
        "mode": "deep" if settings.deep_analysis else "standard",
        "strictness": settings.strictness,
        "prompt": prompt_text,
        "contact_sheets": game.extraction.contact_sheets if game.extraction else [],
        "agent_command": f"Analyse la game {game.id} avec la skill tft-review",
    }


@router.post("/{game_id}/review", response_model=GameRecord)
def import_review(request: Request, game_id: str, payload: ImportReviewRequest) -> GameRecord:
    """Validate and save a review JSON produced by Antigravity, Copilot, Gemini Free, or Ollama."""
    db = _db(request)
    updated = db.save_review(
        game_id=game_id,
        review=payload.review,
        placement=payload.placement,
        comp_name=payload.comp_name,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Game introuvable.")
    return updated


@router.post("/{game_id}/analyze-ollama", response_model=GameRecord)
async def analyze_with_ollama(request: Request, game_id: str) -> GameRecord:
    """Run local VLM review via Ollama (e.g. local GPU via host.docker.internal:11434)."""
    db = _db(request)
    game = db.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail="Game introuvable.")

    settings = db.get_settings()
    taxonomy = db.get_taxonomy_map()
    recurrence = compute_recurrence_summary(db.list_games(), settings, taxonomy=taxonomy)
    try:
        review = await run_ollama_review(game, settings, recurrence, taxonomy=taxonomy)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Échec Ollama ({settings.ollama_url} / {settings.ollama_model}) : {exc}",
        ) from exc

    updated = db.save_review(game.id, review)
    assert updated is not None
    return updated


@router.get("/{game_id}/calibration-frame")
def get_calibration_frame(request: Request, game_id: str, ts: float = 210.0) -> FileResponse:
    """Extract and serve a single JPEG frame for interactive HUD ROI calibration."""
    game = _db(request).get_game(game_id)
    if not game or not game.video_path:
        raise HTTPException(status_code=404, detail="Aucune vidéo disponible pour calibrer.")
    out = GAMES_DATA_DIR / game_id / f"calibration_{int(ts)}s.jpg"
    res = extract_preview_frame(Path(game.video_path), out, timestamp_sec=ts)
    if not res or not res.exists():
        raise HTTPException(
            status_code=500,
            detail="Impossible d'extraire une frame (vérifie que FFmpeg/OpenCV est actif dans le Dev Container).",
        )
    return FileResponse(res, media_type="image/jpeg")


@router.get("/{game_id}/video")
def stream_video(request: Request, game_id: str):
    """Stream local .mp4 replay with HTTP Range support for instant timeline seeking."""
    game = _db(request).get_game(game_id)
    if not game or not game.video_path:
        raise HTTPException(status_code=404, detail="Pas de fichier vidéo pour cette game.")
    video_path = Path(game.video_path)
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Fichier vidéo introuvable sur le disque.")

    file_size = video_path.stat().st_size
    range_header = request.headers.get("range")
    chunk_size = 1024 * 1024  # 1 MiB

    if not range_header:
        return FileResponse(video_path, media_type="video/mp4")

    match = RANGE_HEADER_RE.fullmatch(range_header.strip().lower())
    if not match or (not match.group(1) and not match.group(2)):
        raise HTTPException(status_code=416, detail="En-tête Range invalide.")

    start_str, end_str = match.group(1), match.group(2)
    if start_str:
        start = int(start_str)
        end = int(end_str) if end_str else min(start + chunk_size * 4 - 1, file_size - 1)
    else:
        suffix_len = int(end_str)
        start = max(0, file_size - suffix_len)
        end = file_size - 1
    end = min(end, file_size - 1)
    if start > end or start >= file_size:
        raise HTTPException(status_code=416, detail="Range invalide.")

    content_length = end - start + 1

    def iter_range():
        with video_path.open("rb") as fh:
            fh.seek(start)
            remaining = content_length
            while remaining > 0:
                data = fh.read(min(chunk_size, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    headers = {
        "Content-Range": f"bytes {start}-{end}/{file_size}",
        "Accept-Ranges": "bytes",
        "Content-Length": str(content_length),
    }
    return StreamingResponse(
        iter_range(),
        status_code=206,
        headers=headers,
        media_type="video/mp4",
    )
