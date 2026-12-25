"""SQLite persistence layer for games, reviews, mistakes, adaptive taxonomy, settings, and HUD profiles."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Iterator

from app.config import DB_PATH, ensure_directories, get_env_overrides
from app.models import (
    ERROR_TAXONOMY,
    AnalysisSettings,
    ErrorDefinition,
    ExtractionSummary,
    GameRecord,
    HudProfile,
    ReviewPayload,
    normalize_error_tag,
)


class Database:
    """Thin, explicit SQLite repository with adaptive error taxonomy + normalized mistakes table."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or DB_PATH

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS hud_profiles (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS error_taxonomy (
                    tag TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    category TEXT NOT NULL,
                    default_severity TEXT NOT NULL,
                    description TEXT NOT NULL,
                    recommendation TEXT NOT NULL DEFAULT '',
                    is_custom INTEGER NOT NULL DEFAULT 0,
                    origin TEXT NOT NULL DEFAULT 'builtin',
                    parent_tag TEXT,
                    discovered_in_game_id TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS games (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    played_at TEXT NOT NULL,
                    set_name TEXT NOT NULL DEFAULT 'Set actuel',
                    patch TEXT NOT NULL DEFAULT 'latest',
                    placement INTEGER,
                    comp_name TEXT NOT NULL DEFAULT 'Non identifiée',
                    video_filename TEXT,
                    video_path TEXT,
                    duration_sec REAL NOT NULL DEFAULT 0.0,
                    status TEXT NOT NULL DEFAULT 'uploaded',
                    is_demo INTEGER NOT NULL DEFAULT 0,
                    extraction_json TEXT,
                    riot_match_json TEXT,
                    review_json TEXT
                );

                CREATE TABLE IF NOT EXISTS mistakes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    game_id TEXT NOT NULL,
                    error_tag TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    timestamp_sec REAL NOT NULL,
                    lp_cost INTEGER NOT NULL DEFAULT 0,
                    summary TEXT NOT NULL,
                    FOREIGN KEY (game_id) REFERENCES games(id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_mistakes_game_id ON mistakes(game_id);
                CREATE INDEX IF NOT EXISTS idx_mistakes_tag ON mistakes(error_tag);
                CREATE INDEX IF NOT EXISTS idx_games_played_at ON games(played_at DESC);
                """
            )
            now = datetime.now(UTC).isoformat()
            if conn.execute("SELECT 1 FROM settings WHERE id = 1").fetchone() is None:
                conn.execute(
                    "INSERT INTO settings (id, payload, updated_at) VALUES (1, ?, ?)",
                    (AnalysisSettings().model_dump_json(), now),
                )
            if conn.execute("SELECT 1 FROM hud_profiles WHERE id = 'default_1080p'").fetchone() is None:
                default_hud = HudProfile()
                conn.execute(
                    "INSERT INTO hud_profiles (id, name, payload, updated_at) VALUES (?, ?, ?, ?)",
                    (default_hud.id, default_hud.name, default_hud.model_dump_json(), now),
                )
            # Seed baseline taxonomy idempotently (preserving any AI-discovered/custom labels)
            for defn in ERROR_TAXONOMY.values():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO error_taxonomy (
                        tag, label, category, default_severity, description,
                        recommendation, is_custom, origin, parent_tag,
                        discovered_in_game_id, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 0, 'builtin', NULL, NULL, ?)
                    """,
                    (
                        defn.tag,
                        defn.label,
                        defn.category,
                        defn.default_severity,
                        defn.description,
                        defn.recommendation,
                        now,
                    ),
                )

    # --- Adaptive Error Taxonomy ---

    def _row_to_error_def(self, row: sqlite3.Row) -> ErrorDefinition:
        return ErrorDefinition(
            tag=row["tag"],
            label=row["label"],
            category=row["category"],
            default_severity=row["default_severity"],
            description=row["description"],
            recommendation=row["recommendation"],
            is_custom=bool(row["is_custom"]),
            origin=row["origin"],
            parent_tag=row["parent_tag"],
            discovered_in_game_id=row["discovered_in_game_id"],
        )

    def list_taxonomy(self) -> list[ErrorDefinition]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM error_taxonomy ORDER BY is_custom DESC, category ASC, tag ASC"
            ).fetchall()
            return [self._row_to_error_def(r) for r in rows]

    def get_taxonomy_map(self) -> dict[str, ErrorDefinition]:
        return {d.tag: d for d in self.list_taxonomy()}

    def upsert_taxonomy_label(self, defn: ErrorDefinition) -> ErrorDefinition:
        tag = normalize_error_tag(defn.tag)
        parent = normalize_error_tag(defn.parent_tag) if defn.parent_tag else None
        normalized = defn.model_copy(update={"tag": tag, "parent_tag": parent})
        now = datetime.now(UTC).isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO error_taxonomy (
                    tag, label, category, default_severity, description,
                    recommendation, is_custom, origin, parent_tag,
                    discovered_in_game_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(tag) DO UPDATE SET
                    label = excluded.label,
                    category = excluded.category,
                    default_severity = excluded.default_severity,
                    description = excluded.description,
                    recommendation = CASE
                        WHEN excluded.recommendation != '' THEN excluded.recommendation
                        ELSE error_taxonomy.recommendation
                    END,
                    parent_tag = COALESCE(excluded.parent_tag, error_taxonomy.parent_tag)
                """,
                (
                    normalized.tag,
                    normalized.label,
                    normalized.category,
                    normalized.default_severity,
                    normalized.description,
                    normalized.recommendation,
                    1 if normalized.is_custom else 0,
                    normalized.origin,
                    normalized.parent_tag,
                    normalized.discovered_in_game_id,
                    now,
                ),
            )
        return normalized

    def delete_custom_label(self, tag: str) -> bool:
        norm = normalize_error_tag(tag)
        with self.connect() as conn:
            cur = conn.execute(
                "DELETE FROM error_taxonomy WHERE tag = ? AND is_custom = 1", (norm,)
            )
            return cur.rowcount > 0

    def merge_taxonomy_labels(self, source_tag: str, target_tag: str) -> int:
        """Merge a duplicate/overlapping label into a canonical target label across history."""
        src = normalize_error_tag(source_tag)
        dst = normalize_error_tag(target_tag)
        if src == dst:
            return 0

        updated_rows = 0
        with self.connect() as conn:
            dst_exists = conn.execute(
                "SELECT 1 FROM error_taxonomy WHERE tag = ?", (dst,)
            ).fetchone()
            if not dst_exists:
                raise ValueError(f"Tag cible introuvable : {dst}")

            cur = conn.execute(
                "UPDATE mistakes SET error_tag = ? WHERE error_tag = ?", (dst, src)
            )
            updated_rows = cur.rowcount

            # Rewrite occurrences inside stored review_json documents so UI stays consistent
            game_rows = conn.execute(
                "SELECT id, review_json FROM games WHERE review_json IS NOT NULL"
            ).fetchall()
            for gr in game_rows:
                review = ReviewPayload.model_validate_json(gr["review_json"])
                changed = False
                for tp in review.turning_points:
                    if normalize_error_tag(tp.error_tag) == src:
                        tp.error_tag = dst
                        changed = True
                for aug in review.augment_audits:
                    if aug.error_tag and normalize_error_tag(aug.error_tag) == src:
                        aug.error_tag = dst
                        changed = True
                for pos in review.positioning_audits:
                    if pos.error_tag and normalize_error_tag(pos.error_tag) == src:
                        pos.error_tag = dst
                        changed = True
                for m in review.mistakes:
                    if normalize_error_tag(m.error_tag) == src:
                        m.error_tag = dst
                        changed = True
                if changed:
                    conn.execute(
                        "UPDATE games SET review_json = ? WHERE id = ?",
                        (review.model_dump_json(), gr["id"]),
                    )

            conn.execute("DELETE FROM error_taxonomy WHERE tag = ? AND is_custom = 1", (src,))
        return updated_rows

    # --- Settings ---

    def get_settings(self, include_secrets: bool = True) -> AnalysisSettings:
        """Return effective settings merging SQLite preferences with `.env` overrides."""
        with self.connect() as conn:
            row = conn.execute("SELECT payload FROM settings WHERE id = 1").fetchone()
            settings = (
                AnalysisSettings.model_validate_json(row["payload"])
                if row
                else AnalysisSettings()
            )

        env = get_env_overrides()
        env_sources: dict[str, bool] = {}

        if not settings.riot_id and env.get("RIOT_ID"):
            settings.riot_id = env["RIOT_ID"]
            env_sources["riot_id"] = True
        elif env.get("RIOT_ID") and settings.riot_id == env["RIOT_ID"]:
            env_sources["riot_id"] = True

        env_region = env.get("RIOT_REGION", "").lower()
        if env_region in ("europe", "americas", "asia", "sea") and (
            not settings.riot_region or settings.riot_region == "europe"
        ):
            settings.riot_region = env_region  # type: ignore[assignment]
            env_sources["riot_region"] = True

        if not settings.riot_api_key and env.get("RIOT_API_KEY"):
            settings.riot_api_key = env["RIOT_API_KEY"] if include_secrets else ""
            env_sources["riot_api_key"] = True
        elif env.get("RIOT_API_KEY") and settings.riot_api_key == env["RIOT_API_KEY"]:
            if not include_secrets:
                settings.riot_api_key = ""
            env_sources["riot_api_key"] = True
        elif settings.riot_api_key and not include_secrets:
            # Never expose any stored Riot API key back to the browser in plaintext
            settings.riot_api_key = ""

        if env.get("OLLAMA_URL") and settings.ollama_url == "http://host.docker.internal:11434":
            settings.ollama_url = env["OLLAMA_URL"]
            env_sources["ollama_url"] = True

        if env.get("OLLAMA_MODEL") and settings.ollama_model == "qwen2.5vl:7b":
            settings.ollama_model = env["OLLAMA_MODEL"]
            env_sources["ollama_model"] = True

        if not settings.replays_dir and env.get("TFT_REPLAYS_DIR"):
            settings.replays_dir = env["TFT_REPLAYS_DIR"]
            env_sources["replays_dir"] = True
        elif env.get("TFT_REPLAYS_DIR") and settings.replays_dir == env["TFT_REPLAYS_DIR"]:
            env_sources["replays_dir"] = True

        settings.env_sources = env_sources
        return settings

    def save_settings(self, settings: AnalysisSettings) -> AnalysisSettings:
        # Preserve an already-stored SQLite Riot API key when UI submits an empty masked field
        preserved_key = settings.riot_api_key
        if not preserved_key:
            with self.connect() as conn:
                row = conn.execute("SELECT payload FROM settings WHERE id = 1").fetchone()
                if row:
                    prev = AnalysisSettings.model_validate_json(row["payload"])
                    preserved_key = prev.riot_api_key

        to_store = settings.model_copy(
            update={"env_sources": {}, "riot_api_key": preserved_key}
        )
        now = datetime.now(UTC).isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO settings (id, payload, updated_at)
                VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET payload = excluded.payload, updated_at = excluded.updated_at
                """,
                (to_store.model_dump_json(), now),
            )
        return self.get_settings(include_secrets=True)

    # --- HUD Profiles ---

    def list_hud_profiles(self) -> list[HudProfile]:
        with self.connect() as conn:
            rows = conn.execute("SELECT payload FROM hud_profiles ORDER BY id").fetchall()
            return [HudProfile.model_validate_json(r["payload"]) for r in rows]

    def get_hud_profile(self, profile_id: str) -> HudProfile:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT payload FROM hud_profiles WHERE id = ?", (profile_id,)
            ).fetchone()
            if not row:
                return HudProfile()
            return HudProfile.model_validate_json(row["payload"])

    def save_hud_profile(self, profile: HudProfile) -> HudProfile:
        now = datetime.now(UTC).isoformat()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO hud_profiles (id, name, payload, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    payload = excluded.payload,
                    updated_at = excluded.updated_at
                """,
                (profile.id, profile.name, profile.model_dump_json(), now),
            )
        return profile

    # --- Games ---

    def _row_to_game(self, row: sqlite3.Row) -> GameRecord:
        return GameRecord(
            id=row["id"],
            title=row["title"],
            created_at=row["created_at"],
            played_at=row["played_at"],
            set_name=row["set_name"],
            patch=row["patch"],
            placement=row["placement"],
            comp_name=row["comp_name"],
            video_filename=row["video_filename"],
            video_path=row["video_path"],
            duration_sec=row["duration_sec"],
            status=row["status"],
            is_demo=bool(row["is_demo"]),
            extraction=(
                ExtractionSummary.model_validate_json(row["extraction_json"])
                if row["extraction_json"]
                else None
            ),
            riot_match=json.loads(row["riot_match_json"]) if row["riot_match_json"] else None,
            review=(
                ReviewPayload.model_validate_json(row["review_json"])
                if row["review_json"]
                else None
            ),
        )

    def _register_review_discovered_labels(
        self, conn: sqlite3.Connection, game_id: str, review: ReviewPayload
    ) -> list[str]:
        """Persist any AI-discovered labels cleanly without duplicating existing taxonomy tags."""
        existing = {
            r["tag"] for r in conn.execute("SELECT tag FROM error_taxonomy").fetchall()
        }
        now = datetime.now(UTC).isoformat()
        newly_added: list[str] = []

        # 1. Explicit structured discovered_labels from AI
        for item in review.discovered_labels:
            tag = normalize_error_tag(item.tag)
            if tag in existing:
                continue
            parent = normalize_error_tag(item.parent_tag) if item.parent_tag else None
            if parent and parent not in existing:
                parent = None
            conn.execute(
                """
                INSERT OR IGNORE INTO error_taxonomy (
                    tag, label, category, default_severity, description,
                    recommendation, is_custom, origin, parent_tag,
                    discovered_in_game_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 1, 'ai_discovered', ?, ?, ?)
                """,
                (
                    tag,
                    item.label.strip() or tag.replace("_", " ").title(),
                    item.category,
                    item.default_severity,
                    item.description.strip() or item.label,
                    item.recommendation.strip()
                    or "Corrige cette habitude précise sur tes 3 prochaines parties consécutives.",
                    parent,
                    game_id,
                    now,
                ),
            )
            existing.add(tag)
            newly_added.append(tag)

        # 2. Safety net: if AI used a brand-new tag in mistakes without declaring discovered_labels
        for mistake in review.normalized_mistakes():
            tag = normalize_error_tag(mistake.error_tag)
            if tag in existing:
                continue
            conn.execute(
                """
                INSERT OR IGNORE INTO error_taxonomy (
                    tag, label, category, default_severity, description,
                    recommendation, is_custom, origin, parent_tag,
                    discovered_in_game_id, created_at
                )
                VALUES (?, ?, 'turning_point', ?, ?, ?, 1, 'ai_discovered', NULL, ?, ?)
                """,
                (
                    tag,
                    tag.replace("_", " ").title(),
                    mistake.severity,
                    mistake.summary,
                    "Corrige cette erreur spécifique découverte en review sur tes 3 prochaines games.",
                    game_id,
                    now,
                ),
            )
            existing.add(tag)
            newly_added.append(tag)

        return newly_added

    def upsert_game(self, game: GameRecord) -> GameRecord:
        with self.connect() as conn:
            if game.review:
                self._register_review_discovered_labels(conn, game.id, game.review)
                game.review.mistakes = game.review.normalized_mistakes()

            conn.execute(
                """
                INSERT INTO games (
                    id, title, created_at, played_at, set_name, patch,
                    placement, comp_name, video_filename, video_path,
                    duration_sec, status, is_demo, extraction_json,
                    riot_match_json, review_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    played_at = excluded.played_at,
                    set_name = excluded.set_name,
                    patch = excluded.patch,
                    placement = excluded.placement,
                    comp_name = excluded.comp_name,
                    video_filename = excluded.video_filename,
                    video_path = excluded.video_path,
                    duration_sec = excluded.duration_sec,
                    status = excluded.status,
                    is_demo = excluded.is_demo,
                    extraction_json = excluded.extraction_json,
                    riot_match_json = excluded.riot_match_json,
                    review_json = excluded.review_json
                """,
                (
                    game.id,
                    game.title,
                    game.created_at,
                    game.played_at,
                    game.set_name,
                    game.patch,
                    game.placement,
                    game.comp_name,
                    game.video_filename,
                    game.video_path,
                    game.duration_sec,
                    game.status,
                    1 if game.is_demo else 0,
                    game.extraction.model_dump_json() if game.extraction else None,
                    json.dumps(game.riot_match, ensure_ascii=False) if game.riot_match else None,
                    game.review.model_dump_json() if game.review else None,
                ),
            )
            if game.review:
                self._sync_mistakes(conn, game.id, game.review)
        return game

    def _sync_mistakes(self, conn: sqlite3.Connection, game_id: str, review: ReviewPayload) -> None:
        conn.execute("DELETE FROM mistakes WHERE game_id = ?", (game_id,))
        for item in review.normalized_mistakes():
            conn.execute(
                """
                INSERT INTO mistakes (game_id, error_tag, severity, stage, timestamp_sec, lp_cost, summary)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    game_id,
                    normalize_error_tag(item.error_tag),
                    item.severity,
                    item.stage,
                    item.timestamp_sec,
                    item.lp_cost,
                    item.summary,
                ),
            )

    def save_extraction(self, game_id: str, extraction: ExtractionSummary) -> GameRecord | None:
        game = self.get_game(game_id)
        if not game:
            return None
        game.extraction = extraction
        game.duration_sec = extraction.duration_sec
        if game.status == "uploaded":
            game.status = "extracted"
        return self.upsert_game(game)

    def save_riot_match(
        self,
        game_id: str,
        match_data: dict,
        placement: int | None = None,
        comp_name: str | None = None,
    ) -> GameRecord | None:
        game = self.get_game(game_id)
        if not game:
            return None
        game.riot_match = match_data
        if placement is not None:
            game.placement = placement
        if comp_name:
            game.comp_name = comp_name
        set_num = match_data.get("tft_set_number")
        if set_num:
            game.set_name = f"Set {set_num}"
        game_ver = str(match_data.get("game_version") or "")
        if game_ver:
            game.patch = game_ver[:24]
        return self.upsert_game(game)

    def save_review(
        self,
        game_id: str,
        review: ReviewPayload,
        placement: int | None = None,
        comp_name: str | None = None,
    ) -> GameRecord | None:
        game = self.get_game(game_id)
        if not game:
            return None
        review.mistakes = review.normalized_mistakes()
        game.review = review
        if not game.is_demo:
            game.status = "reviewed"
        if placement is not None:
            game.placement = placement
        if comp_name:
            game.comp_name = comp_name
        return self.upsert_game(game)

    def list_games(self, include_demo: bool = True) -> list[GameRecord]:
        with self.connect() as conn:
            if include_demo:
                rows = conn.execute(
                    "SELECT * FROM games ORDER BY played_at DESC, created_at DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM games WHERE is_demo = 0 ORDER BY played_at DESC, created_at DESC"
                ).fetchall()
            return [self._row_to_game(r) for r in rows]

    def get_game(self, game_id: str) -> GameRecord | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
            return self._row_to_game(row) if row else None

    def delete_game(self, game_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM games WHERE id = ?", (game_id,))
            return cur.rowcount > 0

    def count_games(self) -> int:
        with self.connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM games").fetchone()
            return int(row["cnt"]) if row else 0


def init_db(db_path: Path | None = None, seed_demo: bool = True) -> Database:
    """Initialize directories, SQLite schema, adaptive taxonomy, and optional demo seed data."""
    ensure_directories()
    db = Database(db_path)
    db.init_schema()
    if seed_demo and db.count_games() == 0:
        from app.demo_seed import seed_demo_games

        seed_demo_games(db)
    return db
