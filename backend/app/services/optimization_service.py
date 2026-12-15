"""OR-Tools resource optimization service bridging database state and CP-SAT solver."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Department, OptimizationRun, Shift, Staff, StaffAssignment
from intelligence.optimization.resource_optimizer import optimize_staff_allocation


def _load_optimization_inputs(db: Session, horizon_days: int = 3) -> Dict[str, Any]:
    """Extract staff, upcoming shift slots, and existing assignments from DB."""
    dept_by_id = {d.id: d for d in db.scalars(select(Department)).all()}
    staff_rows = db.scalars(select(Staff).order_by(Staff.id.asc())).all()
    staff_records: List[Dict[str, Any]] = [
        {
            "id": s.id,
            "staff_code": s.staff_code,
            "full_name": s.full_name,
            "department_code": dept_by_id[s.department_id].code,
            "role": s.role,
            "qualification": s.qualification,
            "preferred_shift": s.preferred_shift,
            "max_weekly_hours": s.max_weekly_hours,
            "assigned_hours_week": s.assigned_hours_week,
            "is_available": s.is_available,
            "leave_status": s.leave_status,
            "cross_trained_departments": s.cross_trained_departments,
            "hourly_cost_index": s.hourly_cost_index,
        }
        for s in staff_rows
    ]

    today = date.today()
    window_end = today + timedelta(days=max(1, horizon_days) - 1)
    shift_rows = db.scalars(
        select(Shift)
        .where(Shift.shift_date >= today, Shift.shift_date <= window_end)
        .order_by(Shift.shift_date.asc(), Shift.department_id.asc(), Shift.shift_type.asc())
    ).all()
    if len(shift_rows) < horizon_days * 15:
        max_sd = db.scalar(select(func.max(Shift.shift_date)))
        if max_sd:
            shift_rows = db.scalars(
                select(Shift)
                .where(Shift.shift_date >= max_sd - timedelta(days=horizon_days - 1))
                .order_by(Shift.shift_date.asc(), Shift.department_id.asc(), Shift.shift_type.asc())
            ).all()

    shift_slots: List[Dict[str, Any]] = [
        {
            "id": sh.id,
            "shift_date": sh.shift_date,
            "department_code": dept_by_id[sh.department_id].code,
            "shift_type": sh.shift_type,
            "duration_hours": sh.duration_hours,
            "required_staff": sh.required_staff,
            "required_qualification": sh.required_qualification,
        }
        for sh in shift_rows
    ]

    shift_ids = [sh.id for sh in shift_rows]
    shift_id_set = set(shift_ids)
    existing_assignments: List[Dict[str, Any]] = []
    if shift_ids:
        assigns = db.scalars(
            select(StaffAssignment).where(
                StaffAssignment.shift_id.in_(shift_ids),
                StaffAssignment.assignment_status == "Confirmed",
            )
        ).all()
        existing_assignments = [
            {"staff_id": a.staff_id, "shift_id": a.shift_id} for a in assigns
        ]

    # Compute confirmed hours already worked/scheduled in the same ISO weeks OUTSIDE shift_slots
    prior_week_hours: Dict[int, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
    if shift_rows:
        min_d = min(sh.shift_date for sh in shift_rows) - timedelta(days=6)
        max_d = max(sh.shift_date for sh in shift_rows) + timedelta(days=6)
        week_assign_rows = db.execute(
            select(StaffAssignment.staff_id, Shift.id, Shift.shift_date, Shift.duration_hours)
            .join(Shift, StaffAssignment.shift_id == Shift.id)
            .where(
                StaffAssignment.assignment_status == "Confirmed",
                Shift.shift_date >= min_d,
                Shift.shift_date <= max_d,
            )
        ).all()
        for st_id, sh_id, sh_d, dur in week_assign_rows:
            if sh_id not in shift_id_set:
                iso = sh_d.isocalendar()
                prior_week_hours[st_id][f"{iso.year}-W{iso.week:02d}"] += int(dur)

    for rec in staff_records:
        rec["prior_week_hours"] = dict(prior_week_hours.get(int(rec["id"]), {}))

    return {
        "staff_records": staff_records,
        "shift_slots": shift_slots,
        "existing_assignments": existing_assignments,
    }


def run_and_save_optimization(
    db: Session,
    scenario_label: str = "Operational Staffing Optimization",
    horizon_days: int = 3,
    allow_slack: bool = True,
    apply_proposed: bool = False,
) -> Dict[str, Any]:
    """Execute Google OR-Tools CP-SAT optimization and persist the run record."""
    inputs = _load_optimization_inputs(db, horizon_days=horizon_days)
    result = optimize_staff_allocation(
        staff_records=inputs["staff_records"],
        shift_slots=inputs["shift_slots"],
        existing_assignments=inputs["existing_assignments"],
        allow_slack=allow_slack,
    )

    if apply_proposed and result["changed_assignments"]:
        existing_pairs = {(a["staff_id"], a["shift_id"]) for a in inputs["existing_assignments"]}
        shift_hours_by_id = {sh["id"]: int(sh["duration_hours"]) for sh in inputs["shift_slots"]}
        added_hours_by_staff: Dict[int, int] = defaultdict(int)
        for ch in result["changed_assignments"]:
            pair = (ch["staff_id"], ch["shift_id"])
            if pair not in existing_pairs:
                db.add(
                    StaffAssignment(
                        staff_id=ch["staff_id"],
                        shift_id=ch["shift_id"],
                        assignment_status="Confirmed",
                        is_proposed=True,
                        notes=f"Approved from OR-Tools run ({scenario_label})",
                    )
                )
                added_hours_by_staff[ch["staff_id"]] += shift_hours_by_id.get(ch["shift_id"], 8)
        if added_hours_by_staff:
            affected_staff = db.scalars(
                select(Staff).where(Staff.id.in_(list(added_hours_by_staff.keys())))
            ).all()
            for st_obj in affected_staff:
                st_obj.assigned_hours_week += added_hours_by_staff.get(st_obj.id, 0)
        db.flush()

    max_run_id = db.scalar(select(func.max(OptimizationRun.id))) or 0
    run_code = f"OPT-{max_run_id + 101}"
    input_summary = {
        "horizon_days": horizon_days,
        "allow_slack": allow_slack,
        "staff_pool_size": len(inputs["staff_records"]),
        "available_staff": sum(1 for s in inputs["staff_records"] if s["is_available"]),
        "shift_slots_evaluated": len(inputs["shift_slots"]),
    }

    run_obj = OptimizationRun(
        run_code=run_code,
        scenario_label=scenario_label,
        status=result["status"],
        objective_value=result["objective_value"],
        unfilled_before=result["unfilled_before"],
        unfilled_after=result["unfilled_after"],
        reassignments_count=result["reassignments_count"],
        input_summary_json=json.dumps(input_summary),
        result_payload_json=json.dumps(result),
        explanation=result["explanation"],
        created_at=datetime.now(timezone.utc),
    )
    db.add(run_obj)
    db.commit()
    db.refresh(run_obj)

    if apply_proposed:
        from app.services.intelligence_sync import sync_operational_intelligence

        sync_operational_intelligence(db)

    return _format_run(run_obj)


def get_optimization_run(db: Session, run_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a single persisted optimization run by ID."""
    run_obj = db.scalar(select(OptimizationRun).where(OptimizationRun.id == run_id))
    return _format_run(run_obj) if run_obj else None


def list_optimization_runs(db: Session, limit: int = 10) -> List[Dict[str, Any]]:
    """List recent OR-Tools optimization runs."""
    runs = db.scalars(
        select(OptimizationRun).order_by(OptimizationRun.created_at.desc(), OptimizationRun.id.desc()).limit(limit)
    ).all()
    return [_format_run(r) for r in runs]


def _format_run(run_obj: OptimizationRun) -> Dict[str, Any]:
    return {
        "id": run_obj.id,
        "run_code": run_obj.run_code,
        "scenario_label": run_obj.scenario_label,
        "status": run_obj.status,
        "objective_value": run_obj.objective_value,
        "unfilled_before": run_obj.unfilled_before,
        "unfilled_after": run_obj.unfilled_after,
        "reassignments_count": run_obj.reassignments_count,
        "input_summary": json.loads(run_obj.input_summary_json),
        "result": json.loads(run_obj.result_payload_json),
        "explanation": run_obj.explanation,
        "created_at": run_obj.created_at.isoformat(),
    }
