import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import require_api_process, settings

log = logging.getLogger("dolab")


def create_app() -> FastAPI:
    require_api_process(settings)

    from .db import engine, is_sqlite
    from .export import Cleaner
    from .routers import (admin, auth, conversations, dashboard, designs, donations, heritage, items, listings,
                          market_status, orders, outfits, photos, reports, reviews, sync)
    from .sqlite_schema import ensure_sqlite_schema

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # SQLite is for local development and the quick test run only: create its tables here.
        # PostgreSQL tables come from the migrations alone (alembic upgrade head, run by the deploy
        # identity before the server starts); the API role cannot create tables there at all.
        if is_sqlite:
            # Also adds columns that newer code needs to an older development database, or refuses
            # to start with a clear message (app.sqlite_schema; review of #81).
            added = ensure_sqlite_schema(engine)
            if added:
                log.warning("SQLite database brought up to date: added %s", ", ".join(added))
        # Export files left by a crash: removed now, then every 10 minutes (plan 4.3).
        cleaner = Cleaner()
        cleaner.start()
        try:
            yield
        finally:
            cleaner.stop()

    app = FastAPI(title="DOLAB API", version="0.1.0", lifespan=lifespan)
    if settings.cors_origins:
        # Exact origins only (no wildcard, refused in config). No cookies: the API uses bearer tokens.
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
            # Response headers the web app reads: the item count and how long to wait after a 429.
            expose_headers=["X-Total-Count", "Retry-After"],
            max_age=600,
        )
    # All endpoints live under /v1 so the contract can change later without breaking old clients.
    for module in (auth, items, photos, donations, dashboard, outfits, market_status, listings, conversations, orders,
                   reports, reviews, admin, heritage, designs, sync):
        app.include_router(module.router, prefix="/v1")
    # The designers' corner's review queue (PRD H3; notice #219), under /admin like the market's.
    app.include_router(designs.review_router, prefix="/v1")

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str | int]:
        # The restore generation this server stamps on profile versions (design, section 5.3): the
        # restore procedure's closing check and the daily check compare it with the highest
        # generation in ops/restore-generations.json (plan 4.10.1أ; notice #95).
        return {"status": "ok", "restore_generation": settings.restore_generation}

    return app


app = create_app()
