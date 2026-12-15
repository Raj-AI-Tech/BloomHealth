"""Smart bed management and predictive bed occupancy routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_demo_admin
from app.database.connection import get_db
from app.models import User
from app.schemas.common import BedStatusUpdate
from app.services.bed_service import get_bed_forecasts, list_beds, update_bed_status

router = APIRouter(prefix="/beds", tags=["Bed Management"])


@router.get("")
def read_beds(
    department: Optional[str] = Query(default="ALL"),
    status: Optional[str] = Query(default="ALL"),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """List hospital beds with department, status, and search filters."""
    return list_beds(db, department_code=department, status=status, search=search)


@router.get("/forecast")
def read_bed_forecast(db: Session = Depends(get_db)):
    """Return department-aware 24h/48h/72h bed occupancy projections and shortage risk."""
    return get_bed_forecasts(db)


@router.patch("/{bed_id}/status")
def patch_bed_status(
    bed_id: int,
    payload: BedStatusUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_demo_admin),
):
    """Update a bed's operational status and recalculate dependent alerts."""
    try:
        updated = update_bed_status(db, bed_id=bed_id, new_status=payload.status, notes=payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail="Bed not found.")
    return updated
