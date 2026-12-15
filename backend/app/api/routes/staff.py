"""Staff availability and shift planning routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.staff_service import (
    get_shifts_schedule,
    get_staff_availability_summary,
    list_staff,
)

router = APIRouter(prefix="/staff", tags=["Staff Intelligence"])


@router.get("")
def read_staff(
    department: Optional[str] = Query(default="ALL"),
    role: Optional[str] = Query(default="ALL"),
    available_only: bool = Query(default=False),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """List fictional staff members with qualification and availability metadata."""
    return list_staff(
        db,
        department_code=department,
        role=role,
        available_only=available_only,
        search=search,
    )


@router.get("/availability")
def read_staff_availability(db: Session = Depends(get_db)):
    """Return staff availability breakdown and upcoming 72h shift coverage gaps."""
    return get_staff_availability_summary(db)


@router.get("/shifts")
def read_staff_shifts(
    days: int = Query(default=7, ge=1, le=30),
    department: Optional[str] = Query(default="ALL"),
    db: Session = Depends(get_db),
):
    """Return shift slots and assigned staff for the requested window."""
    return get_shifts_schedule(db, days=days, department_code=department)
