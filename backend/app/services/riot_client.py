"""Optional Riot Games TFT Match-V1 enrichment client."""

from __future__ import annotations

from typing import Any
from urllib.parse import quote

import httpx

ALLOWED_RIOT_REGIONS = {"europe", "americas", "asia", "sea"}


async def fetch_latest_tft_match(
    riot_id: str,
    region: str,
    api_key: str,
) -> dict[str, Any]:
    """Fetch the player's latest TFT match from Riot Match-V1 API.

    Args:
        riot_id: Format "GameName#TAG"
        region: Regional routing ("europe", "americas", "asia", "sea")
        api_key: Riot developer API key
    """
    if not api_key.strip():
        raise ValueError("Clé API Riot vide. Renseigne une clé dans Settings ou utilise le mode 100 % .mp4.")
    if "#" not in riot_id:
        raise ValueError("Format Riot ID invalide. Exemple attendu : Pseudo#EUW")

    normalized_region = region.strip().lower()
    if normalized_region not in ALLOWED_RIOT_REGIONS:
        raise ValueError(
            f"Région Riot invalide ('{region}'). Valeurs autorisées : {', '.join(sorted(ALLOWED_RIOT_REGIONS))}."
        )

    game_name, tag_line = riot_id.split("#", 1)
    safe_game_name = quote(game_name.strip(), safe="")
    safe_tag_line = quote(tag_line.strip(), safe="")
    if not safe_game_name or not safe_tag_line:
        raise ValueError("Riot ID incomplet (Pseudo#TAG requis).")

    headers = {"X-Riot-Token": api_key.strip()}
    base = f"https://{normalized_region}.api.riotgames.com"

    async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
        acc_resp = await client.get(
            f"{base}/riot/account/v1/accounts/by-riot-id/{safe_game_name}/{safe_tag_line}"
        )
        acc_resp.raise_for_status()
        puuid = acc_resp.json()["puuid"]

        ids_resp = await client.get(
            f"{base}/tft/match/v1/matches/by-puuid/{puuid}/ids", params={"count": 1}
        )
        ids_resp.raise_for_status()
        match_ids = ids_resp.json()
        if not match_ids:
            raise ValueError("Aucun match TFT récent trouvé pour ce Riot ID.")

        match_id = match_ids[0]
        match_resp = await client.get(f"{base}/tft/match/v1/matches/{match_id}")
        match_resp.raise_for_status()
        match_data = match_resp.json()

    info = match_data.get("info", {})
    participants = info.get("participants", [])
    me = next((p for p in participants if p.get("puuid") == puuid), None)

    lobby_summary = [
        {
            "placement": p.get("placement"),
            "level": p.get("level"),
            "last_round": p.get("last_round"),
            "augments": p.get("augments", []),
            "traits": [
                {"name": t.get("name"), "tier": t.get("tier_current")}
                for t in p.get("traits", [])
                if t.get("tier_current", 0) > 0
            ],
            "units": [
                {
                    "character_id": u.get("character_id"),
                    "tier": u.get("tier"),
                    "items": u.get("itemNames", []),
                }
                for u in p.get("units", [])
            ],
        }
        for p in sorted(participants, key=lambda x: x.get("placement", 9))
    ]

    top_traits = []
    if me:
        active_traits = sorted(
            [t for t in me.get("traits", []) if t.get("tier_current", 0) > 0],
            key=lambda t: (t.get("style", 0), t.get("num_units", 0)),
            reverse=True,
        )
        top_traits = [t.get("name", "").split("_")[-1] for t in active_traits[:2]]

    return {
        "match_id": match_id,
        "game_version": info.get("game_version"),
        "tft_set_number": info.get("tft_set_number"),
        "player_placement": me.get("placement") if me else None,
        "player_level": me.get("level") if me else None,
        "player_comp_guess": " / ".join(top_traits) if top_traits else "Comp Riot Match",
        "player_augments": me.get("augments", []) if me else [],
        "lobby": lobby_summary,
    }
