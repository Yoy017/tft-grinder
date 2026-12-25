"""Multi-game recurrence engine, Discipline Index, and punitive gameplay debt scoring."""

from __future__ import annotations

from collections import defaultdict

from app.models import (
    ERROR_TAXONOMY,
    AnalysisSettings,
    DisciplineGrade,
    ErrorDefinition,
    GameRecord,
    GameTrendPoint,
    RecurrenceStatus,
    RecurrenceSummary,
    RecurringErrorStat,
    Severity,
)

SEVERITY_RANK: dict[Severity, int] = {"CRITICAL": 3, "MAJOR": 2, "MINOR": 1}


def compute_recurrence_summary(
    games: list[GameRecord],
    settings: AnalysisSettings,
    taxonomy: dict[str, ErrorDefinition] | None = None,
) -> RecurrenceSummary:
    """Compute ruthless multi-game recurrence analytics across reviewed games."""
    tax_map = taxonomy if taxonomy is not None else ERROR_TAXONOMY
    reviewed = [g for g in games if g.review is not None]
    reviewed.sort(key=lambda g: (g.played_at, g.created_at), reverse=True)

    window_size = settings.recurrence_window_games
    threshold = settings.recurrence_alert_threshold
    window_games = reviewed[:window_size]

    if not reviewed:
        return RecurrenceSummary(
            total_games_reviewed=0,
            window_size=window_size,
            alert_threshold=threshold,
            discipline_index=100,
            discipline_grade="DIAMOND",
            total_lp_burned_window=0,
            avg_scouting_stage4=0.0,
            active_alerts=[],
            recurring_errors=[],
            trend_series=[],
        )

    tag_total_games: dict[str, set[str]] = defaultdict(set)
    tag_window_games: dict[str, list[str]] = defaultdict(list)
    tag_lp_burned: dict[str, int] = defaultdict(int)
    tag_max_severity: dict[str, Severity] = {}
    tag_last_stage: dict[str, str] = {}
    game_tags_ordered: list[set[str]] = []

    for idx, game in enumerate(reviewed):
        assert game.review is not None
        mistakes = game.review.normalized_mistakes()
        tags_in_game: set[str] = set()
        for m in mistakes:
            tags_in_game.add(m.error_tag)
            tag_total_games[m.error_tag].add(game.id)
            prev_sev = tag_max_severity.get(m.error_tag)
            if prev_sev is None or SEVERITY_RANK[m.severity] > SEVERITY_RANK[prev_sev]:
                tag_max_severity[m.error_tag] = m.severity
            if m.error_tag not in tag_last_stage:
                tag_last_stage[m.error_tag] = m.stage
            if idx < window_size:
                tag_lp_burned[m.error_tag] += m.lp_cost
        if idx < window_size:
            for tag in tags_in_game:
                tag_window_games[tag].append(game.id)
        game_tags_ordered.append(tags_in_game)

    recurring_errors: list[RecurringErrorStat] = []
    for tag, all_game_ids in tag_total_games.items():
        streak = 0
        for g_tags in game_tags_ordered:
            if tag in g_tags:
                streak += 1
            else:
                break

        window_ids = tag_window_games.get(tag, [])
        count_in_window = len(window_ids)
        defn = tax_map.get(tag)
        severity: Severity = tag_max_severity.get(
            tag, defn.default_severity if defn else "MAJOR"
        )

        status: RecurrenceStatus
        if count_in_window == 0:
            status = "CLEARED"
        elif severity == "CRITICAL" and (count_in_window >= threshold or streak >= 2):
            status = "BLOCKING"
        elif count_in_window >= threshold or streak >= 2:
            status = "RECIDIVIST"
        else:
            status = "WATCH"

        recurring_errors.append(
            RecurringErrorStat(
                tag=tag,
                label=defn.label if defn else tag.replace("_", " ").title(),
                category=defn.category if defn else "turning_point",
                severity=severity,
                count_in_window=count_in_window,
                total_count=len(all_game_ids),
                current_streak=streak,
                lp_burned=tag_lp_burned.get(tag, 0),
                status=status,
                last_seen_stage=tag_last_stage.get(tag, "4-2"),
                games_affected=window_ids,
                recommendation=(
                    defn.recommendation
                    if defn and defn.recommendation
                    else "Corrige cette habitude précise sur tes 3 prochaines parties consécutives."
                ),
                is_custom=defn.is_custom if defn else True,
                origin=defn.origin if defn else "ai_discovered",
                parent_tag=defn.parent_tag if defn else None,
            )
        )

    status_weight = {"BLOCKING": 4, "RECIDIVIST": 3, "WATCH": 2, "CLEARED": 1}
    recurring_errors.sort(
        key=lambda e: (
            status_weight[e.status],
            SEVERITY_RANK[e.severity],
            e.current_streak,
            e.count_in_window,
            e.lp_burned,
        ),
        reverse=True,
    )

    active_alerts = [
        e for e in recurring_errors if e.status in ("BLOCKING", "RECIDIVIST")
    ]

    total_lp_burned_window = sum(
        g.review.estimated_lp_lost for g in window_games if g.review
    )
    avg_review_score = sum(
        g.review.overall_score for g in window_games if g.review
    ) / max(len(window_games), 1)

    base_score = avg_review_score * 10.0
    blocking_penalty = sum(
        14 + (e.current_streak * 5) for e in recurring_errors if e.status == "BLOCKING"
    )
    recidivist_penalty = sum(
        7 + (e.current_streak * 2) for e in recurring_errors if e.status == "RECIDIVIST"
    )
    strictness_mult = 1.15 if settings.strictness == "ruthless" else 0.90
    raw_discipline = base_score - (blocking_penalty + recidivist_penalty) * strictness_mult
    discipline_index = max(0, min(100, int(round(raw_discipline))))

    grade: DisciplineGrade
    if any(e.status == "BLOCKING" for e in recurring_errors) and discipline_index < 45:
        grade = "CRITICAL_DEBT"
    elif discipline_index >= 85:
        grade = "CHALLENGER"
    elif discipline_index >= 70:
        grade = "MASTER"
    elif discipline_index >= 52:
        grade = "DIAMOND"
    else:
        grade = "HARDSTUCK"

    stage4_scouts_list: list[int] = []
    trend_series: list[GameTrendPoint] = []
    for g in reversed(window_games):
        assert g.review is not None
        s4 = next(
            (s.scout_count for s in g.review.scouting_by_stage if s.stage.startswith("Stage 4") or s.stage == "4"),
            0,
        )
        stage4_scouts_list.append(s4)
        crit_count = sum(
            1 for m in g.review.normalized_mistakes() if m.severity == "CRITICAL"
        )
        trend_series.append(
            GameTrendPoint(
                game_id=g.id,
                label=g.title[:22],
                played_at=g.played_at,
                placement=g.placement,
                overall_score=g.review.overall_score,
                stage4_scouts=s4,
                critical_errors=crit_count,
                lp_lost=g.review.estimated_lp_lost,
            )
        )

    avg_scouting_stage4 = (
        round(sum(stage4_scouts_list) / len(stage4_scouts_list), 1)
        if stage4_scouts_list
        else 0.0
    )

    return RecurrenceSummary(
        total_games_reviewed=len(reviewed),
        window_size=window_size,
        alert_threshold=threshold,
        discipline_index=discipline_index,
        discipline_grade=grade,
        total_lp_burned_window=total_lp_burned_window,
        avg_scouting_stage4=avg_scouting_stage4,
        active_alerts=active_alerts,
        recurring_errors=recurring_errors,
        trend_series=trend_series,
    )
