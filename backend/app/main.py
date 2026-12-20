"""FastAPI application entry point for BloomHealth."""

from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.api.routes import (
    admissions,
    alerts,
    beds,
    dashboard,
    health,
    intelligence_ops,
    inventory,
    staff,
)
from app.core.config import get_settings
from app.core.logging import logger
from app.database.connection import SessionLocal
from app.database.seed import seed_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database and ensure synthetic demo dataset & ML model are ready."""
    logger.info("Starting BloomHealth API...")
    if settings.app_env != "development" and "change-in-production" in settings.secret_key:
        logger.warning("Default SECRET_KEY detected outside development; configure SECRET_KEY env var.")
    db = SessionLocal()
    try:
        counts = seed_database(db)
        logger.info("Database ready: %s", counts)
    finally:
        db.close()
    yield
    logger.info("Shutting down BloomHealth API.")


settings = get_settings()

app = FastAPI(
    title="BloomHealth API",
    description=(
        "Predictive Hospital Intelligence & Dynamic Resource Optimization Platform. "
        "Operational decision-support only; uses synthetic demonstration data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex or None,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal operational error occurred. Please check server logs."},
    )


@app.get("/", tags=["System"])
def read_root():
    """Root status endpoint for service discovery and quick health inspection."""
    return {
        "service": "BloomHealth API",
        "status": "ok",
        "health": "/api/health",
        "docs": "/docs",
        "notice": "Operational decision-support API using synthetic demonstration data.",
    }


app.include_router(health.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(admissions.router, prefix="/api")
app.include_router(beds.router, prefix="/api")
app.include_router(staff.router, prefix="/api")
app.include_router(inventory.router, prefix="/api")
app.include_router(alerts.router, prefix="/api")
app.include_router(intelligence_ops.router, prefix="/api")
