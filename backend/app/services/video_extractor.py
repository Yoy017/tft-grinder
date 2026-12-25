"""Local hybrid video extraction service (FFmpeg + OpenCV + OCR + Contact Sheets).

Designed to run at full speed inside the VS Code Dev Container (where OpenCV,
FFmpeg, and Tesseract are installed) while gracefully degrading with actionable
warnings if executed on a host without video dependencies.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image, ImageDraw

from app.config import GAMES_DATA_DIR
from app.models import ExtractedEvent, ExtractionSummary, HudProfile, RoiRect

try:
    import cv2  # type: ignore
except ImportError:  # pragma: no cover - outside Dev Container
    cv2 = None

try:
    import pytesseract  # type: ignore
except ImportError:  # pragma: no cover - outside Dev Container
    pytesseract = None

STAGE_PATTERN = re.compile(r"\b([1-7])\s*[-–]\s*([1-7])\b")


def roi_to_pixels(roi: RoiRect, width: int, height: int) -> tuple[int, int, int, int]:
    """Convert normalized ROI rectangle to clamped integer pixel coordinates (x1, y1, x2, y2)."""
    x1 = max(0, min(width - 1, int(round(roi.x * width))))
    y1 = max(0, min(height - 1, int(round(roi.y * height))))
    x2 = max(x1 + 1, min(width, int(round((roi.x + roi.w) * width))))
    y2 = max(y1 + 1, min(height, int(round((roi.y + roi.h) * height))))
    return x1, y1, x2, y2


def compute_board_diff_score(prev_rgb: np.ndarray, curr_rgb: np.ndarray) -> float:
    """Compute normalized [0, 1] mean absolute difference between two resized board crops.

    A sudden large delta (> 0.22) outside gradual combat movement typically indicates a
    scouting camera switch to another player's arena or carousel transition.
    """
    if prev_rgb.shape != curr_rgb.shape:
        return 0.0
    diff = np.abs(prev_rgb.astype(np.float32) - curr_rgb.astype(np.float32))
    return float(np.mean(diff) / 255.0)


def format_timestamp(seconds: float) -> str:
    total = max(0, int(round(seconds)))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def build_contact_sheet(
    frame_entries: list[tuple[Path, str]],
    output_path: Path,
    cols: int = 3,
    tile_size: tuple[int, int] = (640, 360),
) -> Path | None:
    """Assemble multiple keyframes into a compact, labeled contact sheet JPEG.

    Keeping images grouped into 1-3 contact sheets drastically reduces token/attachment
    consumption across Antigravity, Copilot, Gemini Free, and local Ollama VLMs.
    """
    valid = [(p, lbl) for p, lbl in frame_entries if p.exists()]
    if not valid:
        return None

    tw, th = tile_size
    header_h = 30
    rows = math.ceil(len(valid) / cols)
    canvas = Image.new("RGB", (cols * tw, rows * (th + header_h)), color=(11, 14, 20))
    draw = ImageDraw.Draw(canvas)

    for idx, (path, label) in enumerate(valid):
        r, c = divmod(idx, cols)
        ox = c * tw
        oy = r * (th + header_h)
        try:
            with Image.open(path) as img:
                resized = img.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
                canvas.paste(resized, (ox, oy + header_h))
        except OSError:
            continue

        # Clean top label strip per tile
        draw.rectangle([ox, oy, ox + tw, oy + header_h], fill=(20, 26, 38))
        draw.text((ox + 10, oy + 8), label, fill=(235, 240, 250))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="JPEG", quality=86, optimize=True)
    return output_path


def _ocr_stage_label(crop_bgr: np.ndarray, lang: str = "eng") -> str | None:
    if pytesseract is None or cv2 is None:
        return None
    try:
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        scaled = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        _, thresh = cv2.threshold(scaled, 155, 255, cv2.THRESH_BINARY)
        text = pytesseract.image_to_string(
            thresh, lang=lang, config="--psm 7 -c tessedit_char_whitelist=0123456789-"
        )
        match = STAGE_PATTERN.search(text)
        if match:
            return f"{match.group(1)}-{match.group(2)}"
    except Exception:
        return None
    return None


def _probe_video_metadata(video_path: Path) -> tuple[float, float, int, int]:
    """Return (duration_sec, fps, width, height) using cv2 or ffprobe."""
    if cv2 is not None:
        cap = cv2.VideoCapture(str(video_path))
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1920)
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1080)
            cap.release()
            duration = frame_count / fps if fps > 0 else 0.0
            return duration, fps, width, height

    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        cmd = [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate:format=duration",
            "-of",
            "json",
            str(video_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode == 0:
            data = json.loads(res.stdout)
            duration = float(data.get("format", {}).get("duration", 0.0))
            streams = data.get("streams", [{}])
            width = int(streams[0].get("width", 1920))
            height = int(streams[0].get("height", 1080))
            fps_str = str(streams[0].get("r_frame_rate", "30/1"))
            num, _, den = fps_str.partition("/")
            fps = float(num) / float(den or 1)
            return duration, fps, width, height

    return 0.0, 30.0, 1920, 1080


def extract_preview_frame(
    video_path: Path,
    output_path: Path,
    timestamp_sec: float = 180.0,
) -> Path | None:
    """Extract a single JPEG frame for interactive HUD calibration."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if cv2 is not None:
        cap = cv2.VideoCapture(str(video_path))
        if cap.isOpened():
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            total_frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0
            target = min(max(0, int(timestamp_sec * fps)), max(0, int(total_frames) - 1))
            cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            ok, frame = cap.read()
            cap.release()
            if ok:
                cv2.imwrite(str(output_path), frame)
                return output_path

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        cmd = [
            ffmpeg,
            "-y",
            "-ss",
            str(max(0.0, timestamp_sec)),
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(output_path),
        ]
        res = subprocess.run(cmd, capture_output=True, check=False)
        if res.returncode == 0 and output_path.exists():
            return output_path
    return None


def extract_game_video(
    game_id: str,
    video_path: Path,
    hud_profile: HudProfile,
    mode: Literal["standard", "deep"] = "standard",
    game_language: str = "fr",
) -> ExtractionSummary:
    """Run local video analysis to extract stages, augment windows, scouting switches, and keyframes."""
    game_dir = GAMES_DATA_DIR / game_id
    frames_dir = game_dir / "frames"
    sheets_dir = game_dir / "sheets"
    frames_dir.mkdir(parents=True, exist_ok=True)
    sheets_dir.mkdir(parents=True, exist_ok=True)

    warnings: list[str] = []
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    duration, fps, width, height = _probe_video_metadata(video_path)
    events: list[ExtractedEvent] = []
    scouting_by_stage: dict[str, int] = {
        "Stage 2": 0,
        "Stage 3": 0,
        "Stage 4": 0,
        "Stage 5+": 0,
    }
    scouting_switches = 0

    if cv2 is None:
        warnings.append(
            "OpenCV (cv2) non installé sur cette machine. Lance le projet dans le .devcontainer VS Code pour l'extraction complète."
        )
        summary = ExtractionSummary(
            game_id=game_id,
            mode=mode,
            duration_sec=duration,
            fps=fps,
            width=width,
            height=height,
            total_frames_extracted=0,
            scouting_switches_detected=0,
            scouting_by_stage_estimate=scouting_by_stage,
            contact_sheets=[],
            events=[],
            warnings=warnings,
        )
        (game_dir / "extraction.json").write_text(
            summary.model_dump_json(indent=2), encoding="utf-8"
        )
        return summary

    # Sampling cadence: fast 1 fps scan for scouting switches + targeted keyframes
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Unable to open video stream: {video_path}")

    board_coords = roi_to_pixels(hud_profile.board_arena, width, height)
    stage_coords = roi_to_pixels(hud_profile.stage_bar, width, height)
    augment_coords = roi_to_pixels(hud_profile.augment_cards, width, height)

    # Standard mode samples keyframes every ~105s (~16 frames); Deep mode every ~50s (~34 frames)
    keyframe_interval_sec = 50 if mode == "deep" else 105
    scan_step_sec = 2  # 0.5 Hz arena scan to detect scouting switches quickly
    ocr_lang = "fra" if game_language == "fr" else "eng"
    if pytesseract is None:
        warnings.append("Tesseract OCR non disponible : estimation des stages par timestamp.")

    prev_board_small: np.ndarray | None = None
    last_scout_ts = -10.0
    last_stage = "2-1"
    last_keyframe_ts = -999.0
    saved_frames: list[tuple[Path, str, str]] = []  # (path, label, group)

    total_sec = int(max(1, duration))
    for sec in range(0, total_sec, scan_step_sec):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(sec * fps))
        ok, frame = cap.read()
        if not ok:
            break

        # 1. Estimate or OCR current stage
        sx1, sy1, sx2, sy2 = stage_coords
        detected_stage = _ocr_stage_label(frame[sy1:sy2, sx1:sx2], lang=ocr_lang)
        if detected_stage:
            last_stage = detected_stage
        else:
            last_stage = _estimate_stage_from_time(sec, duration)

        stage_bucket = _stage_bucket(last_stage)

        # 2. Detect scouting camera switches via abrupt board arena shift
        bx1, by1, bx2, by2 = board_coords
        board_crop = frame[by1:by2, bx1:bx2]
        board_small = cv2.resize(board_crop, (96, 54))
        board_rgb = cv2.cvtColor(board_small, cv2.COLOR_BGR2RGB)
        if prev_board_small is not None:
            diff_score = compute_board_diff_score(prev_board_small, board_rgb)
            if diff_score > 0.24 and (sec - last_scout_ts) >= 4.0:
                scouting_switches += 1
                scouting_by_stage[stage_bucket] = scouting_by_stage.get(stage_bucket, 0) + 1
                last_scout_ts = float(sec)
                events.append(
                    ExtractedEvent(
                        event_type="scout_switch",
                        timestamp_sec=float(sec),
                        stage=last_stage,
                        confidence=round(min(1.0, diff_score * 2.0), 2),
                    )
                )
        prev_board_small = board_rgb

        # 3. Detect likely Augment selection screens (2-1, 3-2, 4-2)
        is_augment_stage = last_stage in ("2-1", "3-2", "4-2")
        ax1, ay1, ax2, ay2 = augment_coords
        aug_crop = frame[ay1:ay2, ax1:ax2]
        # Augment overlays create strong vertical symmetry & elevated edge density in the center zone
        aug_gray = cv2.cvtColor(aug_crop, cv2.COLOR_BGR2GRAY)
        edge_ratio = float(np.mean(cv2.Canny(aug_gray, 80, 180) > 0))
        if is_augment_stage and edge_ratio > 0.085 and not any(
            e.event_type == "augment_screen" and e.stage == last_stage and abs(e.timestamp_sec - sec) < 35
            for e in events
        ):
            fname = f"aug_{last_stage.replace('-', '_')}_{sec:04d}s.jpg"
            fpath = frames_dir / fname
            cv2.imwrite(str(fpath), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
            rel = f"/media/games/{game_id}/frames/{fname}"
            events.append(
                ExtractedEvent(
                    event_type="augment_screen",
                    timestamp_sec=float(sec),
                    stage=last_stage,
                    frame_path=rel,
                    confidence=round(min(1.0, edge_ratio * 6.0), 2),
                )
            )
            saved_frames.append((fpath, f"AUGMENT {last_stage} @ {format_timestamp(sec)}", "augments"))
            continue

        # 4. Periodic keyframe sampling for combats & turning points
        if (sec - last_keyframe_ts) >= keyframe_interval_sec and sec >= 60:
            fname = f"kf_{last_stage.replace('-', '_')}_{sec:04d}s.jpg"
            fpath = frames_dir / fname
            cv2.imwrite(str(fpath), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
            rel = f"/media/games/{game_id}/frames/{fname}"
            events.append(
                ExtractedEvent(
                    event_type="combat_start",
                    timestamp_sec=float(sec),
                    stage=last_stage,
                    frame_path=rel,
                    confidence=0.75,
                )
            )
            group = "lategame" if stage_bucket in ("Stage 4", "Stage 5+") else "midgame"
            saved_frames.append((fpath, f"{last_stage} @ {format_timestamp(sec)}", group))
            last_keyframe_ts = float(sec)

    cap.release()

    # Build compact contact sheets
    contact_sheets: list[str] = []
    sheet_groups = [
        ("augments", "sheet_augments.jpg", 3),
        ("midgame", "sheet_early_mid.jpg", 3),
        ("lategame", "sheet_stage4_late.jpg", 3),
    ]
    for grp_key, sheet_name, cols in sheet_groups:
        grp_items = [(p, lbl) for p, lbl, g in saved_frames if g == grp_key]
        if grp_items:
            out = build_contact_sheet(grp_items, sheets_dir / sheet_name, cols=cols)
            if out:
                contact_sheets.append(f"/media/games/{game_id}/sheets/{sheet_name}")

    summary = ExtractionSummary(
        game_id=game_id,
        mode=mode,
        duration_sec=round(duration, 1),
        fps=round(fps, 2),
        width=width,
        height=height,
        total_frames_extracted=len(saved_frames),
        scouting_switches_detected=scouting_switches,
        scouting_by_stage_estimate=scouting_by_stage,
        contact_sheets=contact_sheets,
        events=events,
        warnings=warnings,
    )
    (game_dir / "extraction.json").write_text(
        summary.model_dump_json(indent=2), encoding="utf-8"
    )
    return summary


def _estimate_stage_from_time(sec: int, duration: float) -> str:
    """Fallback TFT stage estimator when Tesseract OCR cannot read the top HUD."""
    if duration <= 0:
        return "2-1"
    minutes = sec / 60.0
    if minutes < 3.0:
        return "2-1"
    if minutes < 9.0:
        sub = min(6, max(1, int((minutes - 3.0) / 1.0) + 1))
        return f"2-{sub}"
    if minutes < 16.5:
        sub = min(6, max(1, int((minutes - 9.0) / 1.25) + 1))
        return f"3-{sub}"
    if minutes < 24.5:
        sub = min(6, max(1, int((minutes - 16.5) / 1.3) + 1))
        return f"4-{sub}"
    sub = min(6, max(1, int((minutes - 24.5) / 1.4) + 1))
    return f"5-{sub}"


def _stage_bucket(stage: str) -> str:
    if stage.startswith("2-"):
        return "Stage 2"
    if stage.startswith("3-"):
        return "Stage 3"
    if stage.startswith("4-"):
        return "Stage 4"
    return "Stage 5+"
