export type Severity = "CRITICAL" | "MAJOR" | "MINOR";
export type AugmentVerdict = "OPTIMAL" | "QUESTIONABLE" | "GRIEF";
export type ScoutingVerdict = "GOOD" | "LOW" | "CRITICAL";
export type CombatResult = "WIN" | "LOSS";
export type StrictnessLevel = "strict" | "ruthless";
export type AiEngine = "antigravity" | "ollama" | "local_only";
export type GameLanguage = "fr" | "en";
export type RiotRegion = "europe" | "americas" | "asia" | "sea";
export type DisciplineGrade =
  | "CHALLENGER"
  | "MASTER"
  | "DIAMOND"
  | "HARDSTUCK"
  | "CRITICAL_DEBT";
export type RecurrenceStatus = "BLOCKING" | "RECIDIVIST" | "WATCH" | "CLEARED";
export type LabelOrigin = "builtin" | "ai_discovered" | "user";

export interface ErrorDefinition {
  tag: string;
  label: string;
  category: string;
  default_severity: Severity;
  description: string;
  recommendation: string;
  is_custom: boolean;
  origin: LabelOrigin;
  parent_tag?: string | null;
  discovered_in_game_id?: string | null;
}

export interface RoiRect {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface HudProfile {
  id: string;
  name: string;
  stage_bar: RoiRect;
  hp_panel: RoiRect;
  gold_box: RoiRect;
  augment_cards: RoiRect;
  board_arena: RoiRect;
  bench_zone: RoiRect;
}

export interface AnalysisSettings {
  deep_analysis: boolean;
  strictness: StrictnessLevel;
  current_elo: string;
  target_elo: string;
  recurrence_window_games: number;
  recurrence_alert_threshold: number;
  focus_turning_points: boolean;
  focus_augments: boolean;
  focus_positioning_scouting: boolean;
  focus_tempo_eco: boolean;
  ai_engine: AiEngine;
  ollama_url: string;
  ollama_model: string;
  riot_id: string;
  riot_region: RiotRegion;
  riot_api_key: string;
  replays_dir: string;
  game_language: GameLanguage;
  hud_profile_id: string;
  env_sources?: Record<string, boolean>;
}

export interface DiscoveredReplay {
  relative_path: string;
  filename: string;
  folder: string;
  size_mb: number;
  modified_at: string;
  already_imported: boolean;
}

export interface ReplaysFolderResponse {
  directory: string;
  exists: boolean;
  count: number;
  files: string[];
  replays: DiscoveredReplay[];
}

export interface PillarScores {
  turning_points: number;
  augments: number;
  positioning: number;
  scouting: number;
  tempo_eco: number;
}

export interface TurningPoint {
  id: string;
  timestamp_sec: number;
  stage: string;
  title: string;
  severity: Severity;
  error_tag: string;
  what_happened: string;
  consequence: string;
  challenger_play: string;
  lp_cost: number;
  frame_path?: string | null;
}

export interface AugmentAudit {
  stage: string;
  timestamp_sec: number;
  offered: string[];
  rerolled_from: string[];
  chosen: string;
  optimal_pick: string;
  verdict: AugmentVerdict;
  critique: string;
  error_tag?: string | null;
  frame_path?: string | null;
}

export interface StageScoutingStat {
  stage: string;
  scout_count: number;
  recommended_min: number;
  hp_end: number;
  verdict: ScoutingVerdict;
}

export interface PositioningAudit {
  stage: string;
  timestamp_sec: number;
  matchup_note: string;
  result: CombatResult;
  hp_delta: number;
  severity: Severity;
  error_tag?: string | null;
  issue: string;
  fix: string;
  frame_path?: string | null;
}

export interface TaggedMistake {
  error_tag: string;
  severity: Severity;
  stage: string;
  timestamp_sec: number;
  lp_cost: number;
  summary: string;
}

export interface ReviewPayload {
  analysis_mode: "standard" | "deep";
  analyzer: string;
  overall_score: number;
  estimated_lp_lost: number;
  estimated_placements_lost: number;
  summary_verdict: string;
  pillar_scores: PillarScores;
  turning_points: TurningPoint[];
  augment_audits: AugmentAudit[];
  scouting_by_stage: StageScoutingStat[];
  positioning_audits: PositioningAudit[];
  next_session_mandates: string[];
  discovered_labels?: ErrorDefinition[];
  mistakes: TaggedMistake[];
}

export interface ExtractedEvent {
  event_type: "stage_change" | "augment_screen" | "combat_start" | "scout_switch" | "hp_drop";
  timestamp_sec: number;
  stage: string;
  frame_path?: string | null;
  confidence: number;
  metadata: Record<string, unknown>;
}

export interface ExtractionSummary {
  game_id: string;
  mode: "standard" | "deep";
  duration_sec: number;
  fps: number;
  width: number;
  height: number;
  total_frames_extracted: number;
  scouting_switches_detected: number;
  scouting_by_stage_estimate: Record<string, number>;
  contact_sheets: string[];
  events: ExtractedEvent[];
  warnings: string[];
}

export interface GameRecord {
  id: string;
  title: string;
  created_at: string;
  played_at: string;
  set_name: string;
  patch: string;
  placement: number | null;
  comp_name: string;
  video_filename: string | null;
  video_path: string | null;
  duration_sec: number;
  status: "uploaded" | "extracted" | "reviewed" | "demo";
  is_demo: boolean;
  extraction: ExtractionSummary | null;
  riot_match: Record<string, unknown> | null;
  review: ReviewPayload | null;
}

export interface RecurringErrorStat {
  tag: string;
  label: string;
  category: string;
  severity: Severity;
  count_in_window: number;
  total_count: number;
  current_streak: number;
  lp_burned: number;
  status: RecurrenceStatus;
  last_seen_stage: string;
  games_affected: string[];
  recommendation: string;
  is_custom?: boolean;
  origin?: LabelOrigin;
  parent_tag?: string | null;
}

export interface GameTrendPoint {
  game_id: string;
  label: string;
  played_at: string;
  placement: number | null;
  overall_score: number;
  stage4_scouts: number;
  critical_errors: number;
  lp_lost: number;
}

export interface RecurrenceSummary {
  total_games_reviewed: number;
  window_size: number;
  alert_threshold: number;
  discipline_index: number;
  discipline_grade: DisciplineGrade;
  total_lp_burned_window: number;
  avg_scouting_stage4: number;
  active_alerts: RecurringErrorStat[];
  recurring_errors: RecurringErrorStat[];
  trend_series: GameTrendPoint[];
}

export interface PromptPack {
  game_id: string;
  mode: "standard" | "deep";
  strictness: StrictnessLevel;
  prompt: string;
  contact_sheets: string[];
  agent_command: string;
}

export interface OllamaStatus {
  reachable: boolean;
  url: string;
  models: string[];
  error?: string;
}

export interface SetMetaSummary {
  source: string;
  language: string;
  set_number?: string;
  set_name: string;
  patch?: string;
  updated_at: string | null;
  champions_count: number;
  augments_count: number;
  items_count: number;
  note?: string;
}

export type InspectorTab = "verdict" | "augments" | "positioning" | "recurrences";
