"""FastAPI application factory for TFT War Room.

Copyright (c) 2026 Yoy017. All Rights Reserved.
See LICENSE in the repository root for terms.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import GAMES_DATA_DIR, ensure_directories
from app.database import init_db
from app.routers import analytics, games, meta, settings
from app.services.set_data import ensure_latest_set_metadata


def create_app(db_path: Path | None = None, seed_demo: bool = True) -> FastAPI:
    ensure_directories()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        db = init_db(db_path=db_path, seed_demo=seed_demo)
        app.state.db = db
        # Non-blocking background sync of CommunityDragon `latest` metadata on startup
        lang = db.get_settings().game_language
        sync_task = asyncio.create_task(ensure_latest_set_metadata(lang))
        yield
        if not sync_task.done():
            sync_task.cancel()

    app = FastAPI(
        title="TFT War Room API",
        version="0.1.0",
        description="Diamond-to-Challenger automated TFT Game Review backend.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(games.router)
    app.include_router(analytics.router)
    app.include_router(settings.router)
    app.include_router(meta.router)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "tft-war-room"}

    # Serve ONLY extracted keyframes and contact sheets (never expose root DATA_DIR or SQLite DB)
    app.mount("/media/games", StaticFiles(directory=str(GAMES_DATA_DIR)), name="media_games")
    return app


app = create_app()
