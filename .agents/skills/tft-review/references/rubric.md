# Coaching Rubric — Diamond → Challenger (Ruthless Standard)

Target player profile: Reached **Diamond** on their first TFT set (Set 18) and is now climbing the **latest live TFT Set** (dynamically synced from CommunityDragon `latest`). Goal: **Master → Grandmaster → Challenger**.

## Tone & Scoring Discipline
- **No sugarcoating**: Do not praise basic habits (e.g., maintaining 50 gold or finishing a 2-star unit). Focus ruthlessly on what separates Diamond from Challenger.
- **Harsh 0–10 calibration**:
  - `9.0 – 10.0`: Challenger-clean execution (near-zero avoidable LP loss).
  - `7.5 – 8.9`: Master / GM execution (minor micro-leaks only).
  - `5.5 – 7.4`: Typical Diamond game (1–2 costly mid/late leaks or poor scouting).
  - `3.5 – 5.4`: Hardstuck Diamond traps (blind rolldowns, greed augments at low HP, static positioning).
  - `< 3.5`: Severe tilt / autopilot gameplay.

## Core Audit Pillars

### 1. Moments Tournants (Turning Points)
Identify the exact timestamps where expected placement dropped by `>= 1.0`:
- Late or under-committed 4-1 / 4-2 rolldowns in contested lobbies.
- HP bleed in Stage 3 from sitting on 3+ dead components.
- Refusing to play for Top 4 when lowrolling (`EGO_FIRST_OR_EIGHTH`).
- Blindly committing into a double-contested line (`CONTESTED_BLIND_PIVOT`).

### 2. Augment Audits (`2-1`, `3-2`, `4-2`)
- Evaluate offered augments against **board state, components, HP, and lobby tempo** — not theoretical late-game BIS.
- Flag `GRIEF` immediately if an economic/scaling augment is picked under 55 HP at `4-2` or under 65 HP at `3-2` without immediate board stability (`AUGMENT_GREED_LOW_HP`).
- Evaluate whether augment rerolls were used properly (`AUGMENT_REROLL_MISPLAY`).

### 3. Positioning & Scouting
- **Scouting minimums for Diamond → Challenger**:
  - Stage 2: `>= 2` scouts (check opener tempo & contested rerolls)
  - Stage 3: `>= 3` scouts (check lobby direction before committing items)
  - Stage 4: `>= 5` scouts (mandatory before 4-1/4-2 rolldown + late Stage 4 matchups)
  - Stage 5+: `>= 5` scouts (track the 3-opponent pool every single round)
- **Positioning**:
  - Flag static carry placement across consecutive late-game fights (`CARRY_EXPOSED`).
  - Check main tank centering vs enemy primary carry (`FRONTLINE_COLLAPSE`).
  - Verify Shred / Sunder / Anti-heal / CC alignment (`UTILITY_MISPLACED`).

### 4. Recurrence Callouts
Whenever a mistake matches an active recurrence tag from `prompt.md`, explicitly name the streak in `summary_verdict` and in `next_session_mandates`.
