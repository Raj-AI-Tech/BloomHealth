"""Dashboard, departments, and system settings routes."""

from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import require_demo_admin
from app.database.connection import get_db
from app.models import Department, Shift, SystemSetting, User
from app.schemas.common import DepartmentThresholdUpdate, SettingUpdateRequest
from app.services.dashboard_service import get_dashboard_overview
from app.services.intelligence_sync import sync_operational_intelligence

router = APIRouter(tags=["Dashboard & Settings"])


@router.get("/dashboard")
def read_dashboard(db: Session = Depends(get_db)):
    """Return live hospital command center KPIs, charts, department demand, and activity feed."""
    return get_dashboard_overview(db)


@router.get("/departments")
def read_departments(db: Session = Depends(get_db)):
    """List hospital departments and their operational thresholds."""
    depts = db.scalars(select(Department).order_by(Department.id.asc())).all()
    return {
        "is_synthetic": True,
        "departments": [
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "description": d.description,
                "warning_occupancy_pct": d.warning_occupancy_pct,
                "critical_occupancy_pct": d.critical_occupancy_pct,
                "min_staff_morning": d.min_staff_morning,
                "min_staff_evening": d.min_staff_evening,
                "min_staff_night": d.min_staff_night,
                "avg_discharge_rate": d.avg_discharge_rate,
            }
            for d in depts
        ],
    }


@router.patch("/departments/{department_id}/thresholds")
def update_department_thresholds(
    department_id: int,
    payload: DepartmentThresholdUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_demo_admin),
):
    """Update department occupancy warning/critical thresholds and minimum staffing assumptions."""
    dept = db.scalar(select(Department).where(Department.id == department_id))
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")
    if payload.critical_occupancy_pct <= payload.warning_occupancy_pct:
        raise HTTPException(status_code=400, detail="Critical threshold must exceed warning threshold.")

    dept.warning_occupancy_pct = payload.warning_occupancy_pct
    dept.critical_occupancy_pct = payload.critical_occupancy_pct
    dept.min_staff_morning = payload.min_staff_morning
    dept.min_staff_evening = payload.min_staff_evening
    dept.min_staff_night = payload.min_staff_night

    # Propagate updated minimum staffing assumptions to current/future shift slots
    future_shifts = db.scalars(
        select(Shift).where(Shift.department_id == dept.id, Shift.shift_date >= date.today())
    ).all()
    req_by_type = {
        "Morning": payload.min_staff_morning,
        "Evening": payload.min_staff_evening,
        "Night": payload.min_staff_night,
    }
    for sh in future_shifts:
        if sh.shift_type in req_by_type:
            sh.required_staff = req_by_type[sh.shift_type]

    db.commit()

    sync_operational_intelligence(db)
    return {"status": "updated", "department_code": dept.code}


@router.get("/settings")
def read_settings(db: Session = Depends(get_db)):
    """Return persisted system configuration settings."""
    rows = db.scalars(select(SystemSetting).order_by(SystemSetting.key.asc())).all()
    return {
        "settings": [
            {
                "key": s.key,
                "value": s.value,
                "description": s.description,
                "updated_at": s.updated_at.isoformat(),
            }
            for s in rows
        ]
    }


@router.patch("/settings")
def update_settings(
    payload: SettingUpdateRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_demo_admin),
):
    """Update configurable system settings."""
    now = datetime.now(timezone.utc)
    for k, v in payload.updates.items():
        row = db.scalar(select(SystemSetting).where(SystemSetting.key == k))
        if row:
            row.value = v
            row.updated_at = now
        else:
            db.add(SystemSetting(key=k, value=v, description="", updated_at=now))
    db.commit()
    return {"status": "updated", "updated_keys": list(payload.updates.keys())}
