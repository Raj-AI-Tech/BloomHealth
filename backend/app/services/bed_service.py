"""Smart bed management and department-aware predictive occupancy calculations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Admission, Bed, Department, ForecastRecord


VALID_BED_STATUSES = {"Available", "Occupied", "Reserved", "Cleaning", "Maintenance"}


def list_beds(
    db: Session,
    department_code: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Return individual bed inventory with summary distribution counts."""
    stmt = (
        select(Bed, Department.code.label("dept_code"), Department.name.label("dept_name"))
        .join(Department, Bed.department_id == Department.id)
        .order_by(Department.code.asc(), Bed.bed_code.asc())
    )
    if department_code and department_code != "ALL":
        stmt = stmt.where(Department.code == department_code)
    if status and status != "ALL":
        stmt = stmt.where(Bed.status == status)
    if search:
        q = f"%{search.strip()}%"
        stmt = stmt.where((Bed.bed_code.ilike(q)) | (Bed.ward.ilike(q)) | (Bed.bed_category.ilike(q)))

    rows = db.execute(stmt).all()
    beds = [
        {
            "id": b.id,
            "bed_code": b.bed_code,
            "department_code": d_code,
            "department_name": d_name,
            "ward": b.ward,
            "bed_category": b.bed_category,
            "status": b.status,
            "notes": b.notes,
            "expected_turnover_hours": b.expected_turnover_hours,
            "last_updated": b.last_updated.isoformat(),
        }
        for b, d_code, d_name in rows
    ]

    # Always compute hospital-wide totals from all beds for consistent top metrics
    all_beds = db.execute(select(Bed.status)).scalars().all()
    counts = {s: 0 for s in VALID_BED_STATUSES}
    for st in all_beds:
        counts[st] = counts.get(st, 0) + 1

    total = len(all_beds)
    operational = total - counts["Maintenance"]
    occupied = counts["Occupied"]
    available = counts["Available"]
    occupancy_pct = round((occupied / max(1, operational)) * 100.0, 1)

    return {
        "is_synthetic": True,
        "summary": {
            "total_beds": total,
            "operational_beds": operational,
            "occupied_beds": occupied,
            "available_beds": available,
            "reserved_beds": counts["Reserved"],
            "cleaning_beds": counts["Cleaning"],
            "maintenance_beds": counts["Maintenance"],
            "occupancy_pct": occupancy_pct,
        },
        "beds": beds,
    }


def update_bed_status(
    db: Session,
    bed_id: int,
    new_status: str,
    notes: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Validate and persist a bed status change, then sync alerts/recommendations."""
    if new_status not in VALID_BED_STATUSES:
        raise ValueError(f"Invalid bed status: {new_status}")

    bed = db.scalar(select(Bed).where(Bed.id == bed_id))
    if not bed:
        return None

    bed.status = new_status
    if notes is not None:
        bed.notes = notes
    elif new_status == "Available":
        bed.notes = None

    if new_status == "Cleaning":
        bed.expected_turnover_hours = 1.5
    elif new_status == "Maintenance":
        bed.expected_turnover_hours = 12.0
    else:
        bed.expected_turnover_hours = 0.0
    bed.last_updated = datetime.now(timezone.utc)
    db.commit()
    db.refresh(bed)

    # Keep dependent alerts & recommendations synchronized
    from app.services.intelligence_sync import sync_operational_intelligence

    sync_operational_intelligence(db)

    dept = db.scalar(select(Department).where(Department.id == bed.department_id))
    return {
        "id": bed.id,
        "bed_code": bed.bed_code,
        "department_code": dept.code if dept else "",
        "department_name": dept.name if dept else "",
        "ward": bed.ward,
        "bed_category": bed.bed_category,
        "status": bed.status,
        "notes": bed.notes,
        "expected_turnover_hours": bed.expected_turnover_hours,
        "last_updated": bed.last_updated.isoformat(),
    }


def get_bed_forecasts(db: Session) -> Dict[str, Any]:
    """
    Calculate department-aware predictive bed occupancy for 24h, 48h, and 72h horizons:
      Projected Occupancy = Current Occupied + Expected Admissions - Expected Discharges
    """
    departments = db.scalars(select(Department).order_by(Department.id.asc())).all()
    forecasts = db.scalars(
        select(ForecastRecord).order_by(ForecastRecord.horizon_hours.asc())
    ).all()

    fc_by_dept_horizon: Dict[tuple[int, int], ForecastRecord] = {
        (fc.department_id, fc.horizon_hours): fc for fc in forecasts
    }

    # Recent 7-day average discharges per department
    max_adm_date = db.scalar(select(func.max(Admission.admission_date)))
    dept_discharges: Dict[int, float] = {}
    if max_adm_date:
        from datetime import timedelta

        recent_rows = db.execute(
            select(Admission.department_id, func.avg(Admission.discharge_count))
            .where(Admission.admission_date >= max_adm_date - timedelta(days=6))
            .group_by(Admission.department_id)
        ).all()
        dept_discharges = {d_id: float(avg_d) for d_id, avg_d in recent_rows}

    department_projections: List[Dict[str, Any]] = []
    horizon_totals: Dict[int, Dict[str, float]] = {
        24: {"occupied": 0.0, "op_cap": 0.0, "admissions": 0.0, "discharges": 0.0, "projected": 0.0},
        48: {"occupied": 0.0, "op_cap": 0.0, "admissions": 0.0, "discharges": 0.0, "projected": 0.0},
        72: {"occupied": 0.0, "op_cap": 0.0, "admissions": 0.0, "discharges": 0.0, "projected": 0.0},
    }

    for dept in departments:
        dept_beds = db.scalars(select(Bed).where(Bed.department_id == dept.id)).all()
        total = len(dept_beds)
        occupied = sum(1 for b in dept_beds if b.status == "Occupied")
        available = sum(1 for b in dept_beds if b.status == "Available")
        reserved = sum(1 for b in dept_beds if b.status == "Reserved")
        cleaning = sum(1 for b in dept_beds if b.status == "Cleaning")
        maintenance = sum(1 for b in dept_beds if b.status == "Maintenance")
        op_cap = max(1, total - maintenance)
        current_occ_pct = round((occupied / op_cap) * 100.0, 1)

        daily_dis = round(dept_discharges.get(dept.id, occupied * dept.avg_discharge_rate), 1)
        # Discharges can't exceed occupied + incoming on average; keep realistic turnover
        daily_dis = min(daily_dis, float(occupied)) if occupied > 0 else 0.0

        horizons = {}
        running_occ = float(occupied)
        for h in (24, 48, 72):
            fc = fc_by_dept_horizon.get((dept.id, h))
            exp_adm = float(fc.predicted_admissions) if fc else 0.0
            # Expected discharges scale slightly with current/running occupancy
            step_dis = round(max(0.0, daily_dis * (running_occ / max(1.0, float(occupied)))), 1)
            proj_occ = max(0.0, running_occ + exp_adm - step_dis)
            proj_pct = round((proj_occ / op_cap) * 100.0, 1)
            avail_cap = round(op_cap - proj_occ, 1)
            bed_gap = round(max(0.0, proj_occ - op_cap), 1)

            if bed_gap > 0 or proj_pct >= dept.critical_occupancy_pct:
                risk_level = "Critical"
            elif proj_pct >= dept.warning_occupancy_pct:
                risk_level = "Warning"
            else:
                risk_level = "Normal"

            horizons[f"{h}h"] = {
                "forecast_date": fc.forecast_date.isoformat() if fc else None,
                "expected_admissions": round(exp_adm, 1),
                "expected_discharges": round(step_dis, 1),
                "projected_occupancy": round(proj_occ, 1),
                "projected_occupancy_pct": proj_pct,
                "available_capacity": avail_cap,
                "potential_bed_gap": bed_gap,
                "risk_level": risk_level,
            }
            horizon_totals[h]["occupied"] += occupied
            horizon_totals[h]["op_cap"] += op_cap
            horizon_totals[h]["admissions"] += exp_adm
            horizon_totals[h]["discharges"] += step_dis
            horizon_totals[h]["projected"] += proj_occ
            running_occ = proj_occ

        department_projections.append(
            {
                "department_id": dept.id,
                "department_code": dept.code,
                "department_name": dept.name,
                "total_beds": total,
                "operational_capacity": op_cap,
                "occupied_beds": occupied,
                "available_beds": available,
                "reserved_beds": reserved,
                "cleaning_beds": cleaning,
                "maintenance_beds": maintenance,
                "current_occupancy_pct": current_occ_pct,
                "warning_threshold_pct": dept.warning_occupancy_pct,
                "critical_threshold_pct": dept.critical_occupancy_pct,
                "horizons": horizons,
            }
        )

    hospital_horizons = []
    for h in (24, 48, 72):
        t = horizon_totals[h]
        pct = round((t["projected"] / max(1.0, t["op_cap"])) * 100.0, 1)
        hospital_horizons.append(
            {
                "horizon_hours": h,
                "operational_capacity": int(t["op_cap"]),
                "expected_admissions": round(t["admissions"], 1),
                "expected_discharges": round(t["discharges"], 1),
                "projected_occupancy": round(t["projected"], 1),
                "projected_occupancy_pct": pct,
                "potential_bed_gap": round(max(0.0, t["projected"] - t["op_cap"]), 1),
            }
        )

    return {
        "is_synthetic": True,
        "formula": "Projected Occupancy = Current Occupied Beds + Expected Admissions - Expected Discharges",
        "hospital_horizons": hospital_horizons,
        "departments": department_projections,
    }
