"""CommunityDragon `latest` (en_us) TFT Set metadata loader with auto-refresh & offline cache.

Uses English canonical game entities (champions, traits, items, augments) from CommunityDragon
`latest` so names stay 100% aligned with TFTAcademy, MetaTFT, Tactics.tools, and Riot Match-V1,
while the coach speaks French to the player.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from app.config import CACHE_DIR, get_env_overrides

logger = logging.getLogger(__name__)

# Canonical English TFT dataset from CommunityDragon `latest`
CDRAGON_TFT_EN = "https://raw.communitydragon.org/latest/cdragon/tft/en_us.json"
CDRAGON_META_URL = "https://raw.communitydragon.org/latest/content-metadata.json"

DEFAULT_CACHE_TTL_HOURS = 12
PLACEHOLDER_SET_NAME_RE = re.compile(r"^set\s*\d+$", re.IGNORECASE)
SPECIAL_MODE_TOKENS = ("PVE", "TURBO", "TUTORIAL", "EVENT", "PAIRS", "REVIVAL", "CHONCC", "MACAO")


def _cache_file() -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / "tft_set_meta_en_latest.json"


def _is_cache_stale(summary: dict[str, Any], max_age_hours: int = DEFAULT_CACHE_TTL_HOURS) -> bool:
    updated_at = summary.get("updated_at")
    if not updated_at or summary.get("source") != "communitydragon":
        return True
    try:
        ts = datetime.fromisoformat(str(updated_at))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        return datetime.now(UTC) - ts > timedelta(hours=max_age_hours)
    except ValueError:
        return True


def _extract_playable_champions(set_obj: dict[str, Any]) -> list[dict[str, Any]]:
    """Filter out PvE creeps/dummies (empty traits) and deduplicate playable champions."""
    seen: set[tuple[str, int]] = set()
    result: list[dict[str, Any]] = []
    for c in set_obj.get("champions", []) or []:
        name = str(c.get("name") or "").strip()
        traits = [str(t).strip() for t in (c.get("traits") or []) if str(t).strip()]
        cost = int(c.get("cost") or 0)
        if not name or not traits or cost <= 0:
            continue
        key = (name, cost)
        if key in seen:
            continue
        seen.add(key)
        result.append({"name": name, "cost": cost, "traits": traits})
    result.sort(key=lambda x: (x["cost"], x["name"]))
    return result


def _is_standard_ranked_set(num: int, mutator: str) -> bool:
    m = mutator.upper()
    if any(tok in m for tok in SPECIAL_MODE_TOKENS):
        return False
    if m == f"TFTSET{num}":
        return True
    return m.startswith(f"TFTSET{num}") and "_" not in m


def _pick_latest_standard_set(
    raw: dict[str, Any],
) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    """Resolve the highest active standard Ranked TFT set from CommunityDragon `latest` JSON.

    Returns `(set_number_str, set_object, available_sets_summary)`.
    """
    candidates: list[tuple[bool, int, int, str, dict[str, Any]]] = []
    available: list[dict[str, Any]] = []

    set_data = raw.get("setData")
    if isinstance(set_data, list):
        for entry in set_data:
            if not isinstance(entry, dict):
                continue
            num = entry.get("number")
            mutator = str(entry.get("mutator") or "")
            playable = _extract_playable_champions(entry)
            if not isinstance(num, int) or len(playable) < 20:
                continue
            is_std = _is_standard_ranked_set(num, mutator)
            candidates.append((is_std, num, len(playable), str(num), entry))
            available.append(
                {
                    "number": num,
                    "mutator": mutator,
                    "raw_name": str(entry.get("name") or ""),
                    "playable_champions": len(playable),
                    "is_standard": is_std,
                }
            )

    if not candidates:
        sets_dict = raw.get("sets")
        if isinstance(sets_dict, dict):
            for key, entry in sets_dict.items():
                if not isinstance(entry, dict) or not str(key).isdigit():
                    continue
                num = int(key)
                playable = _extract_playable_champions(entry)
                if len(playable) < 20:
                    continue
                candidates.append((True, num, len(playable), str(num), entry))
                available.append(
                    {
                        "number": num,
                        "mutator": f"TFTSet{num}",
                        "raw_name": str(entry.get("name") or ""),
                        "playable_champions": len(playable),
                        "is_standard": True,
                    }
                )

    if not candidates:
        return "latest", {}, []

    # Strictly prioritize standard ranked sets first, then highest set number, then largest roster
    candidates.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    _, _, _, best_key, best_obj = candidates[0]
    available.sort(key=lambda x: (x["is_standard"], x["number"]), reverse=True)
    return best_key, best_obj, available


def _format_display_set_name(latest_key: str, raw_name: str, patch: str) -> str:
    env_override = get_env_overrides().get("TFT_SET_LABEL", "").strip()
    if env_override:
        return env_override

    cleaned_raw = raw_name.strip()
    # Ignore misleading Riot template names like "Set10" attached to newer set numbers
    if cleaned_raw and PLACEHOLDER_SET_NAME_RE.fullmatch(cleaned_raw):
        cleaned_raw = ""

    if latest_key.isdigit():
        if cleaned_raw and f"Set {latest_key}" not in cleaned_raw:
            return f"TFT Latest · {cleaned_raw} (CDragon #{latest_key})"
        return f"TFT Latest (Patch {patch} · CDragon #{latest_key})"
    return f"TFT Latest (Patch {patch})"


def load_cached_set_summary(lang: str = "en") -> dict[str, Any]:
    """Return compact cached metadata of the latest TFT Set (canonical English game entities)."""
    _ = lang  # CDragon data always uses canonical English entities
    path = _cache_file()
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            # Re-apply optional TFT_SET_LABEL override from .env dynamically
            env_override = get_env_overrides().get("TFT_SET_LABEL", "").strip()
            if env_override:
                data["set_name"] = env_override
            return data
        except json.JSONDecodeError:
            pass

    env_override = get_env_overrides().get("TFT_SET_LABEL", "").strip()
    return {
        "source": "offline-fallback",
        "language": "en",
        "set_number": "latest",
        "set_name": env_override or "TFT Latest (CDragon en_us)",
        "patch": "latest",
        "updated_at": None,
        "champions_count": 0,
        "traits_count": 0,
        "augments_count": 0,
        "items_count": 0,
        "available_sets": [],
        "note": "Synchronisation automatique avec CommunityDragon latest (en_us) dès qu'un accès réseau est disponible.",
    }


def get_active_set_info(lang: str = "en") -> tuple[str, str]:
    """Return `(set_name, patch)` from the latest cached CommunityDragon metadata."""
    summary = load_cached_set_summary(lang)
    set_name = str(summary.get("set_name") or "TFT Latest")
    patch = str(summary.get("patch") or "latest")
    return set_name, patch


async def refresh_set_metadata(lang: str = "en") -> dict[str, Any]:
    """Fetch the latest TFT Set data (en_us) from CommunityDragon `latest` and cache a summary."""
    _ = lang  # Always pull canonical English entity names for Riot API / MetaTFT parity
    async with httpx.AsyncClient(timeout=35.0, follow_redirects=True) as client:
        resp = await client.get(CDRAGON_TFT_EN)
        resp.raise_for_status()
        raw = resp.json()

        patch_version = "latest"
        try:
            meta_resp = await client.get(CDRAGON_META_URL, timeout=8.0)
            if meta_resp.status_code == 200:
                raw_ver = str(meta_resp.json().get("version") or "").strip()
                if raw_ver:
                    parts = raw_ver.split(".")
                    patch_version = ".".join(parts[:2]) if len(parts) >= 2 else raw_ver
        except Exception:
            pass

    latest_key, latest_set, available_sets = _pick_latest_standard_set(raw)
    champions = _extract_playable_champions(latest_set)
    traits = sorted({t.get("name") for t in latest_set.get("traits", []) if t.get("name")})

    all_items = raw.get("items", []) or []
    set_augment_ids = set(latest_set.get("augments", []) or [])
    augments = [
        {"name": it.get("name"), "desc": (it.get("desc") or "")[:140]}
        for it in all_items
        if it.get("name")
        and (
            (set_augment_ids and it.get("apiName") in set_augment_ids)
            or (not set_augment_ids and "Augment" in str(it.get("apiName", "")))
        )
    ]
    items = sorted(
        {
            str(it.get("name")).strip()
            for it in all_items
            if it.get("name") and "Augment" not in str(it.get("apiName", ""))
        }
    )[:140]

    display_name = _format_display_set_name(
        latest_key=latest_key,
        raw_name=str(latest_set.get("name") or ""),
        patch=patch_version,
    )

    summary = {
        "source": "communitydragon",
        "language": "en",
        "set_number": latest_key,
        "set_name": display_name,
        "patch": patch_version,
        "updated_at": datetime.now(UTC).isoformat(),
        "champions_count": len(champions),
        "traits_count": len(traits),
        "augments_count": len(augments),
        "items_count": len(items),
        "champions": champions[:100],
        "traits": traits[:50],
        "augments_sample": augments[:160],
        "available_sets": available_sets[:8],
    }
    _cache_file().write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


async def ensure_latest_set_metadata(
    lang: str = "en",
    max_age_hours: int = DEFAULT_CACHE_TTL_HOURS,
) -> dict[str, Any]:
    """Refresh CommunityDragon `latest` metadata automatically if cache is missing or stale."""
    cached = load_cached_set_summary(lang)
    if not _is_cache_stale(cached, max_age_hours=max_age_hours):
        return cached
    try:
        return await refresh_set_metadata(lang)
    except Exception as exc:
        logger.warning("Unable to auto-refresh CommunityDragon latest metadata: %s", exc)
        return cached
