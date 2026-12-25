"""Pydantic v2 domain models shared across API, extractor, skill, and UI."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

Severity = Literal["CRITICAL", "MAJOR", "MINOR"]
AugmentVerdict = Literal["OPTIMAL", "QUESTIONABLE", "GRIEF"]
ScoutingVerdict = Literal["GOOD", "LOW", "CRITICAL"]
CombatResult = Literal["WIN", "LOSS"]
StrictnessLevel = Literal["strict", "ruthless"]
AiEngine = Literal["antigravity", "ollama", "local_only"]
GameLanguage = Literal["fr", "en"]
RiotRegion = Literal["europe", "americas", "asia", "sea"]
DisciplineGrade = Literal["CHALLENGER", "MASTER", "DIAMOND", "HARDSTUCK", "CRITICAL_DEBT"]

ALLOWED_OLLAMA_HOSTS = {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
FORBIDDEN_REPLAY_ROOTS = {
    "/",
    "/bin",
    "/boot",
    "/dev",
    "/etc",
    "/lib",
    "/lib64",
    "/proc",
    "/root",
    "/run",
    "/sbin",
    "/sys",
    "/usr",
    "/var",
}


def validate_safe_ollama_url(value: str) -> str:
    """Restrict Ollama endpoint to local hosts to prevent SSRF."""
    url = value.strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError("URL Ollama invalide : seuls http et https sont autorisés.")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_OLLAMA_HOSTS:
        raise ValueError(
            f"Hôte Ollama non autorisé ('{host}'). Utilise localhost, 127.0.0.1 ou host.docker.internal."
        )
    if parsed.username or parsed.password:
        raise ValueError("Les identifiants dans l'URL Ollama ne sont pas autorisés.")
    return url


def validate_safe_replays_dir(value: str) -> str:
    """Reject traversal segments and sensitive OS system roots for replays_dir."""
    cleaned = value.strip()
    if not cleaned:
        return ""
    if ".." in Path(cleaned).parts:
        raise ValueError("Le chemin des replays ne doit pas contenir '..'.")
    normalized_posix = cleaned.replace("\\", "/").rstrip("/") or "/"
    low = normalized_posix.lower()
    if low in FORBIDDEN_REPLAY_ROOTS or any(
        low.startswith(f"{root}/")
        for root in ("/etc", "/proc", "/sys", "/dev", "/boot", "/root")
    ):
        raise ValueError("Chemin système sensible refusé pour le dossier des replays.")
    if low.startswith(("c:/windows", "c:/program files", "c:/programdata")):
        raise ValueError("Chemin système Windows refusé pour le dossier des replays.")
    return cleaned
RecurrenceStatus = Literal["BLOCKING", "RECIDIVIST", "WATCH", "CLEARED"]
LabelOrigin = Literal["builtin", "ai_discovered", "user"]
ErrorCategory = Literal["scouting", "positioning", "augments", "turning_point", "tempo_eco"]


def normalize_error_tag(raw_tag: str) -> str:
    """Normalize any error tag to clean SCREAMING_SNAKE_CASE."""
    cleaned = re.sub(r"[^A-Za-z0-9]+", "_", raw_tag.strip()).strip("_").upper()
    return cleaned[:48] or "UNCLASSIFIED_LEAK"


class ErrorDefinition(BaseModel):
    tag: str
    label: str
    category: ErrorCategory = "turning_point"
    default_severity: Severity = "MAJOR"
    description: str
    recommendation: str = ""
    is_custom: bool = False
    origin: LabelOrigin = "builtin"
    parent_tag: str | None = None
    discovered_in_game_id: str | None = None


ERROR_TAXONOMY: dict[str, ErrorDefinition] = {
    "NO_SCOUT_STAGE4": ErrorDefinition(
        tag="NO_SCOUT_STAGE4",
        label="Zéro scouting en Stage 4",
        category="scouting",
        default_severity="CRITICAL",
        description="Absence de scouting avant le rolldown 4-1/4-2 ou avant les combats décisifs de Stage 4.",
        recommendation="Règle obligatoire : minimum 4 scouts en Stage 4 (4-1 avant rolldown, 4-2 post-roll, 4-5, 4-6).",
    ),
    "NO_SCOUT_LATE_POOL": ErrorDefinition(
        tag="NO_SCOUT_LATE_POOL",
        label="Pool adverse non tracké (Stage 5+)",
        category="scouting",
        default_severity="CRITICAL",
        description="Ne pas vérifier les 3 adversaires possibles en late game avant de positionner.",
        recommendation="Stage 5+ : vérifie systématiquement tes 3 adversaires possibles pendant les 12 dernières secondes.",
    ),
    "CARRY_EXPOSED": ErrorDefinition(
        tag="CARRY_EXPOSED",
        label="Carry principal exposé",
        category="positioning",
        default_severity="CRITICAL",
        description="Carry placé face au CC/sniping/wrap adverse ou du mauvais côté par rapport au tank principal.",
        recommendation="Identifie la menace principale (CC/wrap/snipe) avant chaque combat ; ne laisse jamais ton carry statique 2 rounds de suite.",
    ),
    "FRONTLINE_COLLAPSE": ErrorDefinition(
        tag="FRONTLINE_COLLAPSE",
        label="Mauvais angle Frontline",
        category="positioning",
        default_severity="MAJOR",
        description="Tank principal mal centré ou décalé, laissant le board adverse accéder trop tôt à la backline.",
        recommendation="Aligne ton main tank face au carry adverse et évite les trous au centre de la frontline.",
    ),
    "UTILITY_MISPLACED": ErrorDefinition(
        tag="UTILITY_MISPLACED",
        label="Utilitaire mal positionné (Shred/Anti-heal/CC)",
        category="positioning",
        default_severity="MAJOR",
        description="Unité d'anti-heal, shred, sunder ou CC placée loin de la cible prioritaire adverse.",
        recommendation="Place ton porteur de Shred/Sunder/Anti-heal dans le même couloir que ton carry principal.",
    ),
    "AUGMENT_GREED_LOW_HP": ErrorDefinition(
        tag="AUGMENT_GREED_LOW_HP",
        label="Augment éco/scaling greed en low HP",
        category="augments",
        default_severity="CRITICAL",
        description="Choix d'un augment sans combat power immédiat alors que le tempo du lobby ou les HP exigent de stabiliser.",
        recommendation="Sous 65 HP en 3-2 ou sous 50 HP en 4-2 : interdit de prendre un augment sans combat power immédiat.",
    ),
    "AUGMENT_ANTI_SYNERGY": ErrorDefinition(
        tag="AUGMENT_ANTI_SYNERGY",
        label="Augment hors-tempo / anti-synergie",
        category="augments",
        default_severity="MAJOR",
        description="Augment qui ne valorise ni l'opener, ni les composants, ni le cap de la ligne jouée.",
        recommendation="Évalue chaque augment sur ton board + composants actuels, jamais sur une compo rêvée.",
    ),
    "AUGMENT_REROLL_MISPLAY": ErrorDefinition(
        tag="AUGMENT_REROLL_MISPLAY",
        label="Gestion sous-optimale des rerolls d'Augment",
        category="augments",
        default_severity="MINOR",
        description="Reroll gâché sur une option forte ou refus de reroll 3 propositions médiocres.",
        recommendation="Reroll individuellement les choix médiocres en priorité plutôt que de figer un augment moyen.",
    ),
    "MISSED_ROLLDOWN_WINDOW": ErrorDefinition(
        tag="MISSED_ROLLDOWN_WINDOW",
        label="Fenêtre de rolldown ratée",
        category="turning_point",
        default_severity="CRITICAL",
        description="Rolldown trop tardif (4-2/4-5) laissant le lobby vider le pool ou coûtant 2+ défaites évitables.",
        recommendation="Si 2+ joueurs contestent ta ligne, roll en 4-1 plutôt que d'attendre 4-2 avec un pool vidé.",
    ),
    "HP_BLEED_GREED": ErrorDefinition(
        tag="HP_BLEED_GREED",
        label="Saignée d'HP par greed (Stage 3–4)",
        category="tempo_eco",
        default_severity="CRITICAL",
        description="Perte de 25+ HP évitables en Stage 3/4 pour sauvegarder de l'or ou attendre des items BIS.",
        recommendation="Si tu perds 2 combats d'affilée en Stage 3, slam immédiatement tes composants ou pousse un niveau.",
    ),
    "ITEM_SLAMS_LATE": ErrorDefinition(
        tag="ITEM_SLAMS_LATE",
        label="Composants endormis sur le bench",
        category="tempo_eco",
        default_severity="MAJOR",
        description="Refus de slam des items jouables en early/mid game au détriment du tempo et de la win streak.",
        recommendation="Règle Challenger : jamais plus de 3 composants morts sur le bench après 2-5.",
    ),
    "EGO_FIRST_OR_EIGHTH": ErrorDefinition(
        tag="EGO_FIRST_OR_EIGHTH",
        label="Ego Top 1 au lieu de jouer Top 4",
        category="turning_point",
        default_severity="CRITICAL",
        description="Forcer un cap irréaliste sur un spot lowroll au lieu de stabiliser pour sécuriser un Top 4/5.",
        recommendation="Sur un lowroll Stage 4, passe en mode Top 4 : roll à 0 en 4-2/4-5 pour sauver 20–30 LP.",
    ),
    "CONTESTED_BLIND_PIVOT": ErrorDefinition(
        tag="CONTESTED_BLIND_PIVOT",
        label="Commit aveugle sur une ligne contestée",
        category="turning_point",
        default_severity="MAJOR",
        description="S'engager dans une compo déjà contestée par 1–2 joueurs faute de lecture de lobby.",
        recommendation="Avant de slam un item dédié en 3-2, vérifie que la ligne n'est pas déjà double-contestée.",
    ),
    "TRANSITION_MECHANICS": ErrorDefinition(
        tag="TRANSITION_MECHANICS",
        label="Exécution mécanique de transition ratée",
        category="turning_point",
        default_severity="MAJOR",
        description="Tour de pivot paniqué : board plus faible qu'avant le rolldown, paires ratées ou items non posés.",
        recommendation="Prépare tes unités de pivot sur le bench 1 round avant le rolldown et ne vends l'ancien carry qu'après upgrade.",
    ),
}


class RoiRect(BaseModel):
    """Normalized [0, 1] bounding box relative to video width/height."""

    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    w: float = Field(gt=0.0, le=1.0)
    h: float = Field(gt=0.0, le=1.0)


class HudProfile(BaseModel):
    id: str = "default_1080p"
    name: str = "TFTAcademy Standard (16:9)"
    stage_bar: RoiRect = Field(default_factory=lambda: RoiRect(x=0.39, y=0.005, w=0.22, h=0.055))
    hp_panel: RoiRect = Field(default_factory=lambda: RoiRect(x=0.87, y=0.14, w=0.125, h=0.62))
    gold_box: RoiRect = Field(default_factory=lambda: RoiRect(x=0.45, y=0.80, w=0.10, h=0.055))
    augment_cards: RoiRect = Field(default_factory=lambda: RoiRect(x=0.18, y=0.22, w=0.64, h=0.52))
    board_arena: RoiRect = Field(default_factory=lambda: RoiRect(x=0.20, y=0.20, w=0.60, h=0.55))
    bench_zone: RoiRect = Field(default_factory=lambda: RoiRect(x=0.20, y=0.72, w=0.58, h=0.12))


class AnalysisSettings(BaseModel):
    deep_analysis: bool = False
    strictness: StrictnessLevel = "ruthless"
    current_elo: str = "Diamond"
    target_elo: str = "Challenger"
    recurrence_window_games: int = Field(default=5, ge=3, le=30)
    recurrence_alert_threshold: int = Field(default=2, ge=1, le=10)
    focus_turning_points: bool = True
    focus_augments: bool = True
    focus_positioning_scouting: bool = True
    focus_tempo_eco: bool = True
    ai_engine: AiEngine = "antigravity"
    ollama_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "qwen2.5vl:7b"
    riot_id: str = ""
    riot_region: RiotRegion = "europe"
    riot_api_key: str = ""
    replays_dir: str = ""
    game_language: GameLanguage = "fr"
    hud_profile_id: str = "default_1080p"
    env_sources: dict[str, bool] = Field(default_factory=dict)

    @field_validator("ollama_url")
    @classmethod
    def _check_ollama_url(cls, v: str) -> str:
        return validate_safe_ollama_url(v)

    @field_validator("replays_dir")
    @classmethod
    def _check_replays_dir(cls, v: str) -> str:
        return validate_safe_replays_dir(v)


class PillarScores(BaseModel):
    turning_points: float = Field(ge=0.0, le=10.0)
    augments: float = Field(ge=0.0, le=10.0)
    positioning: float = Field(ge=0.0, le=10.0)
    scouting: float = Field(ge=0.0, le=10.0)
    tempo_eco: float = Field(ge=0.0, le=10.0)


class TurningPoint(BaseModel):
    id: str
    timestamp_sec: float = Field(ge=0.0)
    stage: str
    title: str
    severity: Severity
    error_tag: str
    what_happened: str
    consequence: str
    challenger_play: str
    lp_cost: int = Field(default=0, ge=0)
    frame_path: str | None = None


class AugmentAudit(BaseModel):
    stage: str
    timestamp_sec: float = Field(ge=0.0)
    offered: list[str]
    rerolled_from: list[str] = Field(default_factory=list)
    chosen: str
    optimal_pick: str
    verdict: AugmentVerdict
    critique: str
    error_tag: str | None = None
    frame_path: str | None = None


class StageScoutingStat(BaseModel):
    stage: str
    scout_count: int = Field(ge=0)
    recommended_min: int = Field(ge=0)
    hp_end: int = Field(ge=0, le=100)
    verdict: ScoutingVerdict


class PositioningAudit(BaseModel):
    stage: str
    timestamp_sec: float = Field(ge=0.0)
    matchup_note: str
    result: CombatResult
    hp_delta: int
    severity: Severity
    error_tag: str | None = None
    issue: str
    fix: str
    frame_path: str | None = None


class TaggedMistake(BaseModel):
    error_tag: str
    severity: Severity
    stage: str
    timestamp_sec: float = Field(ge=0.0)
    lp_cost: int = Field(default=0, ge=0)
    summary: str


class ReviewPayload(BaseModel):
    analysis_mode: Literal["standard", "deep"] = "standard"
    analyzer: str = "antigravity"
    overall_score: float = Field(ge=0.0, le=10.0)
    estimated_lp_lost: int = Field(ge=0)
    estimated_placements_lost: float = Field(ge=0.0)
    summary_verdict: str
    pillar_scores: PillarScores
    turning_points: list[TurningPoint] = Field(default_factory=list)
    augment_audits: list[AugmentAudit] = Field(default_factory=list)
    scouting_by_stage: list[StageScoutingStat] = Field(default_factory=list)
    positioning_audits: list[PositioningAudit] = Field(default_factory=list)
    next_session_mandates: list[str] = Field(default_factory=list)
    discovered_labels: list[ErrorDefinition] = Field(default_factory=list)
    mistakes: list[TaggedMistake] = Field(default_factory=list)

    def normalized_mistakes(self) -> list[TaggedMistake]:
        """Return explicit mistakes or auto-extract them from review sections."""
        if self.mistakes:
            for item in self.mistakes:
                item.error_tag = normalize_error_tag(item.error_tag)
            return self.mistakes

        derived: list[TaggedMistake] = []
        seen: set[tuple[str, str, int]] = set()
        for tp in self.turning_points:
            tp.error_tag = normalize_error_tag(tp.error_tag)
            key = (tp.error_tag, tp.stage, int(tp.timestamp_sec))
            if key not in seen:
                seen.add(key)
                derived.append(
                    TaggedMistake(
                        error_tag=tp.error_tag,
                        severity=tp.severity,
                        stage=tp.stage,
                        timestamp_sec=tp.timestamp_sec,
                        lp_cost=tp.lp_cost,
                        summary=tp.title,
                    )
                )
        for aug in self.augment_audits:
            if aug.error_tag and aug.verdict != "OPTIMAL":
                aug.error_tag = normalize_error_tag(aug.error_tag)
                sev: Severity = "CRITICAL" if aug.verdict == "GRIEF" else "MAJOR"
                key = (aug.error_tag, aug.stage, int(aug.timestamp_sec))
                if key not in seen:
                    seen.add(key)
                    derived.append(
                        TaggedMistake(
                            error_tag=aug.error_tag,
                            severity=sev,
                            stage=aug.stage,
                            timestamp_sec=aug.timestamp_sec,
                            lp_cost=12 if sev == "CRITICAL" else 6,
                            summary=f"Augment {aug.stage}: {aug.chosen} (optimal: {aug.optimal_pick})",
                        )
                    )
        for pos in self.positioning_audits:
            if pos.error_tag:
                pos.error_tag = normalize_error_tag(pos.error_tag)
                key = (pos.error_tag, pos.stage, int(pos.timestamp_sec))
                if key not in seen:
                    seen.add(key)
                    derived.append(
                        TaggedMistake(
                            error_tag=pos.error_tag,
                            severity=pos.severity,
                            stage=pos.stage,
                            timestamp_sec=pos.timestamp_sec,
                            lp_cost=10 if pos.severity == "CRITICAL" else 5,
                            summary=pos.issue,
                        )
                    )
        return derived


class ExtractedEvent(BaseModel):
    event_type: Literal["stage_change", "augment_screen", "combat_start", "scout_switch", "hp_drop"]
    timestamp_sec: float
    stage: str = "unknown"
    frame_path: str | None = None
    confidence: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExtractionSummary(BaseModel):
    game_id: str
    mode: Literal["standard", "deep"]
    duration_sec: float
    fps: float
    width: int
    height: int
    total_frames_extracted: int
    scouting_switches_detected: int
    scouting_by_stage_estimate: dict[str, int] = Field(default_factory=dict)
    contact_sheets: list[str] = Field(default_factory=list)
    events: list[ExtractedEvent] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class GameRecord(BaseModel):
    id: str
    title: str
    created_at: str
    played_at: str
    set_name: str = "Set actuel"
    patch: str = "latest"
    placement: int | None = None
    comp_name: str = "Non identifiée"
    video_filename: str | None = None
    video_path: str | None = None
    duration_sec: float = 0.0
    status: Literal["uploaded", "extracted", "reviewed", "demo"] = "uploaded"
    is_demo: bool = False
    extraction: ExtractionSummary | None = None
    riot_match: dict[str, Any] | None = None
    review: ReviewPayload | None = None


class RecurringErrorStat(BaseModel):
    tag: str
    label: str
    category: str
    severity: Severity
    count_in_window: int
    total_count: int
    current_streak: int
    lp_burned: int
    status: RecurrenceStatus
    last_seen_stage: str
    games_affected: list[str]
    recommendation: str
    is_custom: bool = False
    origin: LabelOrigin = "builtin"
    parent_tag: str | None = None


class GameTrendPoint(BaseModel):
    game_id: str
    label: str
    played_at: str
    placement: int | None
    overall_score: float
    stage4_scouts: int
    critical_errors: int
    lp_lost: int


class RecurrenceSummary(BaseModel):
    total_games_reviewed: int
    window_size: int
    alert_threshold: int
    discipline_index: int = Field(ge=0, le=100)
    discipline_grade: DisciplineGrade
    total_lp_burned_window: int
    avg_scouting_stage4: float
    active_alerts: list[RecurringErrorStat]
    recurring_errors: list[RecurringErrorStat]
    trend_series: list[GameTrendPoint]
