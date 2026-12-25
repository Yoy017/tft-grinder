# Adaptive Error Taxonomy (Multi-Game Recurrence Engine)

The baseline tags below are pre-seeded in SQLite (`error_taxonomy`). Always check the live taxonomy section inside `prompt.md` first because it also includes **AI-discovered labels** from previous games.

## Anti-Bias & Discovery Protocol
1. **Reuse an existing tag only when it accurately captures the exact root cause** (keeps multi-game recurrence tracking clean).
2. **Never force a broad or inaccurate bucket**: if you observe a distinct Diamond → Challenger leak not covered below — or if a baseline tag is too broad for the exact micro-error (e.g. `STREAK_BROKEN_2_6`, `CAROUSEL_GREED_OVER_COMPONENT`, `BAD_ANVIL_TIMING`, `NO_LATE_SWAP_VS_WRAP`) — define a new `SCREAMING_SNAKE_CASE` tag in `discovered_labels` with `label`, `category`, `default_severity`, `description`, `recommendation`, and optional `parent_tag`.
3. Every discovered label is automatically stored in SQLite and injected into all subsequent game reviews (and can be merged later from Settings if duplicates ever appear).

## Baseline Pre-Seeded Tags

| Tag | Default Severity | Category | Trigger Condition |
| :--- | :--- | :--- | :--- |
| `NO_SCOUT_STAGE4` | `CRITICAL` | `scouting` | `< 3` scouts in Stage 4 or rolling down on 4-1/4-2 without checking lobby |
| `NO_SCOUT_LATE_POOL` | `CRITICAL` | `scouting` | Failing to scout the 3-opponent pool in Stage 5+ |
| `CARRY_EXPOSED` | `CRITICAL` | `positioning` | Primary carry left in enemy CC/wrap/snipe lane or unswapped late game |
| `FRONTLINE_COLLAPSE` | `MAJOR` | `positioning` | Main tank offset from enemy carry or centerline gap exposing backline |
| `UTILITY_MISPLACED` | `MAJOR` | `positioning` | Anti-heal, Shred, Sunder, or CC misaligned from primary threat/tank |
| `AUGMENT_GREED_LOW_HP` | `CRITICAL` | `augments` | Picking eco/scaling augment while low HP or behind lobby tempo |
| `AUGMENT_ANTI_SYNERGY` | `MAJOR` | `augments` | Augment mismatched with opener, components, or realistic board cap |
| `AUGMENT_REROLL_MISPLAY` | `MINOR` | `augments` | Wasted augment reroll or failing to reroll 3 weak choices |
| `MISSED_ROLLDOWN_WINDOW` | `CRITICAL` | `turning_point` | Rolling too late (4-2/4-5) after pool emptied or bleeding 2+ avoidable rounds |
| `HP_BLEED_GREED` | `CRITICAL` | `tempo_eco` | Losing 25+ avoidable HP in Stage 3–4 to hold gold or greed BIS items |
| `ITEM_SLAMS_LATE` | `MAJOR` | `tempo_eco` | Leaving 3+ usable components idle on bench past 2-5 |
| `EGO_FIRST_OR_EIGHTH` | `CRITICAL` | `turning_point` | Forcing a greedy cap on a lowroll instead of rolling to save Top 4/5 |
| `CONTESTED_BLIND_PIVOT` | `MAJOR` | `turning_point` | Committing into a double-contested comp due to missing lobby read |
| `TRANSITION_MECHANICS` | `MAJOR` | `turning_point` | Panicked pivot turn leaving board weaker than pre-rolldown |
