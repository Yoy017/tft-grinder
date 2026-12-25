"""Builds a portable, ruthless Diamond -> Challenger prompt pack with adaptive taxonomy discovery."""

from __future__ import annotations

import json

from app.models import (
    ERROR_TAXONOMY,
    AnalysisSettings,
    ErrorDefinition,
    GameRecord,
    RecurrenceSummary,
)
from app.services.set_data import load_cached_set_summary


def build_review_prompt(
    game: GameRecord,
    settings: AnalysisSettings,
    recurrence: RecurrenceSummary,
    taxonomy: dict[str, ErrorDefinition] | None = None,
) -> str:
    """Create a structured coaching prompt with live evolving taxonomy (anti-bias / high precision)."""
    tax_map = taxonomy if taxonomy is not None else ERROR_TAXONOMY

    mode_label = (
        "ANALYSE AVANCÉE (DEEP CHALLENGER AUDIT)"
        if settings.deep_analysis
        else "ANALYSE STANDARD (CIBLÉE & ÉCONOME EN TOKENS)"
    )
    tone_block = (
        "TON IMPITOYABLE (RUTHLESS) : Zéro complaisance, zéro compliment inutile. "
        "Chaque erreur évitable doit être chiffrée en LP perdus et comparée au play Challenger optimal. "
        "Si le joueur répète une erreur déjà présente dans son historique de récidives ci-dessous, "
        "interpelle-le frontalement."
        if settings.strictness == "ruthless"
        else "TON STRICT (DIAMANT+) : Direct, factuel et exigeant, orienté progression vers Master/Challenger."
    )

    active_pillars: list[str] = []
    if settings.focus_turning_points:
        active_pillars.append("Moments tournants & erreurs majeures qui ont coûté des placements")
    if settings.focus_augments:
        active_pillars.append("Choix d'Augments (2-1, 3-2, 4-2 : options, rerolls, tempo vs cap)")
    if settings.focus_positioning_scouting:
        active_pillars.append("Positionnement en combat & Fréquence de scouting par stage")
    if settings.focus_tempo_eco:
        active_pillars.append("Tempo de lobby, HP economy & slams d'items")

    taxonomy_lines = "\n".join(
        f"- `{defn.tag}` ({defn.default_severity}, {defn.category}"
        f"{', découvert IA' if defn.origin == 'ai_discovered' else ''}"
        f"{f', spécialise {defn.parent_tag}' if defn.parent_tag else ''}) : "
        f"{defn.label} — {defn.description}"
        for defn in tax_map.values()
    )

    recurrence_lines = (
        "\n".join(
            f"- [{e.status}] `{e.tag}` : {e.count_in_window}/{recurrence.window_size} dernières games "
            f"(série actuelle : {e.current_streak} d'affilée, {e.lp_burned} LP brûlés)"
            for e in recurrence.active_alerts
        )
        if recurrence.active_alerts
        else "- Aucune récidive critique active pour l'instant."
    )

    extraction_block = (
        game.extraction.model_dump_json(indent=2)
        if game.extraction
        else "Aucune extraction vidéo locale disponible — base-toi sur les captures fournies."
    )

    riot_block = (
        json.dumps(game.riot_match, ensure_ascii=False, indent=2)
        if game.riot_match
        else "Non renseigné (mode 100 % .mp4)."
    )

    set_meta = load_cached_set_summary("en")
    set_header = (
        f"{set_meta.get('set_name', game.set_name)} "
        f"(Patch {set_meta.get('patch', game.patch)}, source: {set_meta.get('source')})"
    )
    roster_names = [c["name"] for c in set_meta.get("champions", [])[:65] if c.get("name")]
    trait_names = set_meta.get("traits", [])[:35]
    roster_block = (
        f"- **Traits actifs (EN)** : {', '.join(trait_names)}\n"
        f"- **Champions jouables (EN)** : {', '.join(roster_names)}"
        if roster_names
        else "- Roster CommunityDragon non encore synchronisé (utilise la terminologie officielle EN du Set en cours)."
    )

    depth_rules = (
        "- Minimum 4 à 6 `turning_points` détaillés couvrant Stage 3, Stage 4 et late game.\n"
        "- Audit complet des 3 augments (`2-1`, `3-2`, `4-2`) avec analyse des rerolls.\n"
        "- Minimum 4 `positioning_audits` sur les combats décisifs Stage 4–6."
        if settings.deep_analysis
        else "- 3 à 4 `turning_points` majeurs maximum (les plus coûteux en LP).\n"
        "- Audit des 3 augments (`2-1`, `3-2`, `4-2`).\n"
        "- 2 à 3 `positioning_audits` les plus impactants."
    )

    schema_example = {
        "analysis_mode": "deep" if settings.deep_analysis else "standard",
        "analyzer": settings.ai_engine,
        "overall_score": 5.4,
        "estimated_lp_lost": 34,
        "estimated_placements_lost": 2.0,
        "summary_verdict": "Verdict sec et sans concession (2-3 phrases max).",
        "pillar_scores": {
            "turning_points": 5.0,
            "augments": 5.5,
            "positioning": 4.5,
            "scouting": 3.0,
            "tempo_eco": 6.0,
        },
        "discovered_labels": [
            {
                "tag": "CAROUSEL_GREED_OVER_COMPONENT",
                "label": "Greed d'unité au carrousel au lieu du composant clé",
                "category": "tempo_eco",
                "default_severity": "MAJOR",
                "description": "Prioriser un coût d'or marginal au carrousel au lieu du composant critique pour compléter le carry ou l'anti-heal.",
                "recommendation": "Stage 2–3 : prends toujours le composant qui débloque un slam immédiat plutôt que +1 gold.",
                "parent_tag": "ITEM_SLAMS_LATE",
            }
        ],
        "turning_points": [
            {
                "id": "tp-1",
                "timestamp_sec": 1140,
                "stage": "4-2",
                "title": "Rolldown aveugle sans scouting",
                "severity": "CRITICAL",
                "error_tag": "NO_SCOUT_STAGE4",
                "what_happened": "Ce qui s'est passé exactement à l'écran.",
                "consequence": "Impact concret en HP/tempo/placements.",
                "challenger_play": "Ce qu'un Challenger fait exactement dans ce spot.",
                "lp_cost": 18,
                "frame_path": None,
            }
        ],
        "augment_audits": [
            {
                "stage": "2-1",
                "timestamp_sec": 195,
                "offered": ["Option A", "Option B", "Option C"],
                "rerolled_from": [],
                "chosen": "Option A",
                "optimal_pick": "Option B",
                "verdict": "QUESTIONABLE",
                "critique": "Justification tactique précise.",
                "error_tag": "AUGMENT_ANTI_SYNERGY",
                "frame_path": None,
            }
        ],
        "scouting_by_stage": [
            {"stage": "Stage 2", "scout_count": 2, "recommended_min": 2, "hp_end": 88, "verdict": "GOOD"},
            {"stage": "Stage 3", "scout_count": 1, "recommended_min": 3, "hp_end": 62, "verdict": "LOW"},
            {"stage": "Stage 4", "scout_count": 0, "recommended_min": 5, "hp_end": 28, "verdict": "CRITICAL"},
            {"stage": "Stage 5+", "scout_count": 1, "recommended_min": 5, "hp_end": 0, "verdict": "CRITICAL"},
        ],
        "positioning_audits": [
            {
                "stage": "4-5",
                "timestamp_sec": 1390,
                "matchup_note": "Face au board CC / backline access adverse",
                "result": "LOSS",
                "hp_delta": -16,
                "severity": "CRITICAL",
                "error_tag": "CARRY_EXPOSED",
                "issue": "Carry laissé dans le coin droit sans swap malgré la menace en face.",
                "fix": "Swap coin gauche + décaler l'utilitaire en 2e ligne pour absorber le premier cast.",
                "frame_path": None,
            }
        ],
        "next_session_mandates": [
            "Règle non négociable #1 pour les 3 prochaines games",
            "Règle non négociable #2",
        ],
    }

    return f"""Tu es un coach Teamfight Tactics (TFT) niveau **Challenger 1000+ LP** spécialisé dans la progression de joueurs **{settings.current_elo} → {settings.target_elo}**.

## Mode & Exigence
- **Mode** : {mode_label}
- **Référentiel Set (CommunityDragon `latest` en_us)** : {set_header}
- **Langue & Terminologie** : {"Rédige tout le coaching et les explications en **Français**, mais utilise les noms officiels en **Anglais** pour les champions, traits, items et augments (ex: Guinsoo's Rageblade, Sunfire Cape, Hedge Fund — cohérent avec TFTAcademy et Riot API)." if settings.game_language == "fr" else "Write all coaching in English using official English TFT entity names."}
- {tone_block}

## Référentiel Live du Set en cours (CDragon `latest` en_us)
{roster_block}

## Axes prioritaires activés
{chr(10).join(f"- {p}" for p in active_pillars)}

## Dette de gameplay actuelle du joueur (Récidives actives)
{recurrence_lines}

## Taxonomie adaptative d'`error_tag` (Anti-biais & Précision Challenger)
Voici les tags actuellement enregistrés dans la base du joueur :
{taxonomy_lines}

**Protocole de labellisation (IMPORTANT — pas de biais de liste fermée) :**
1. **Réutilise un tag existant UNIQUEMENT s'il capture exactement la cause racine** (pour garder un comptage fiable des récidives).
2. **Interdiction de forcer un tag trop vague ou approximatif !** Si tu détectes une erreur précise de niveau Diamant → Challenger qui n'est pas couverte — ou si un tag existant est trop large pour la nuance observée (ex: `STREAK_BROKEN_2_6`, `CAROUSEL_GREED_OVER_COMPONENT`, `BAD_ANVIL_TIMING`, `NO_LATE_SWAP_VS_WRAP`) — **crée un nouveau tag** en `SCREAMING_SNAKE_CASE` et déclare-le dans `discovered_labels` (avec `parent_tag` optionnel si c'est une spécialisation d'un tag existant). Il sera automatiquement ajouté à la base et suivi sur toutes les prochaines games.
3. Si aucun nouveau label n'est nécessaire sur cette partie, laisse `"discovered_labels": []`.

## Métadonnées de la partie
- **Game ID** : `{game.id}`
- **Titre** : {game.title}
- **Placement connu** : {game.placement if game.placement is not None else "À déduire de la vidéo"}
- **Comp connue** : {game.comp_name}

### Extraction vidéo locale (timestamps, scouting détecté, planches contact)
```json
{extraction_block}
```

### Données Riot Match-V1 (si disponibles)
```json
{riot_block}
```

## Profondeur attendue
{depth_rules}

## Format de sortie OBLIGATOIRE
Réponds **UNIQUEMENT** avec un objet JSON valide (sans texte hors JSON) respectant strictement cette structure :
```json
{json.dumps(schema_example, ensure_ascii=False, indent=2)}
```
"""
