"""Optional local Ollama VLM client (local GPU compatible, e.g. qwen2.5vl:7b / gemma3:4b)."""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any

import httpx

from app.config import GAMES_DATA_DIR
from app.models import (
    AnalysisSettings,
    ErrorDefinition,
    GameRecord,
    RecurrenceSummary,
    ReviewPayload,
    validate_safe_ollama_url,
)
from app.services.prompt_builder import build_review_prompt

JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


async def check_ollama_health(ollama_url: str) -> dict[str, Any]:
    """Check whether Ollama is reachable from the backend / Dev Container."""
    try:
        url = validate_safe_ollama_url(ollama_url)
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(f"{url}/api/tags")
            resp.raise_for_status()
            models = [m.get("name") for m in resp.json().get("models", []) if m.get("name")]
            return {"reachable": True, "url": url, "models": models}
    except Exception as exc:
        return {"reachable": False, "url": ollama_url, "models": [], "error": str(exc)}


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    match = JSON_FENCE_RE.search(text)
    if match:
        text = match.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


async def run_ollama_review(
    game: GameRecord,
    settings: AnalysisSettings,
    recurrence: RecurrenceSummary,
    taxonomy: dict[str, ErrorDefinition] | None = None,
) -> ReviewPayload:
    """Send extracted contact sheets + prompt to local Ollama VLM and validate the JSON output."""
    prompt = build_review_prompt(game, settings, recurrence, taxonomy=taxonomy)
    images_b64: list[str] = []

    sheets_dir = GAMES_DATA_DIR / game.id / "sheets"
    if sheets_dir.exists():
        for img_path in sorted(sheets_dir.glob("*.jpg"))[:3]:
            images_b64.append(base64.b64encode(img_path.read_bytes()).decode("ascii"))

    payload: dict[str, Any] = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "messages": [
            {
                "role": "user",
                "content": prompt,
                **({"images": images_b64} if images_b64 else {}),
            }
        ],
        "options": {"temperature": 0.2},
    }

    url = f"{validate_safe_ollama_url(settings.ollama_url)}/api/chat"
    async with httpx.AsyncClient(timeout=240.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        body = resp.json()

    content = body.get("message", {}).get("content", "")
    parsed = _extract_json_object(content)
    parsed["analyzer"] = f"ollama:{settings.ollama_model}"
    parsed["analysis_mode"] = "deep" if settings.deep_analysis else "standard"
    return ReviewPayload.model_validate(parsed)
