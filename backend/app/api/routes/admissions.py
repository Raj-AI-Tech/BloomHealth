"""Admission history and ML forecasting API routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_demo_admin
from app.database.connection import get_db
from app.models import User
from app.services.admission_service import (
    get_admission_forecasts,
    get_admission_history,
    refresh_forecasts,
)
from app.services.intelligence_sync import sync_operational_intelligence

router = APIRouter(prefix="/admissions", tags=["Admission Forecasting"])


@router.get("/history")
def read_admission_history(
    department: Optional[str] = Query(default="ALL"),
    days: int = Query(default=60, ge=7, le=365),
    db: Session = Depends(get_db),
):
    """Return synthetic historical daily admissions."""
    return get_admission_history(db, department_code=department, days=days)


@router.get("/forecast")
def read_admission_forecast(
    department: Optional[str] = Query(default="ALL"),
    horizon_hours: Optional[int] = Query(default=72, ge=24, le=72),
    db: Session = Depends(get_db),
):
    """Return ML admission forecasts (24h/48h/72h) and honest chronological evaluation metrics."""
    return get_admission_forecasts(db, department_code=department, horizon_hours=horizon_hours)


@router.post("/forecast/refresh")
def trigger_forecast_refresh(
    retrain: bool = Query(default=False),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_demo_admin),
):
    """Re-run ML inference (and optionally retrain) and sync dependent operational alerts."""
    result = refresh_forecasts(db, retrain=retrain)
    sync_operational_intelligence(db)
    return result
