"""Intelligent staff availability, shift planning, and gap analysis service."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Department, Shift, Staff, StaffAssignment


def list_staff(
    db: Session,
    department_code: Optional[str] = None,
    role: Optional[str] = None,
    available_only: bool = False,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """List fictional staff members with filter support."""
    stmt = (
        select(Staff, Department.code.label("dept_code"), Department.name.label("dept_name"))
        .join(Department, Staff.department_id == Department.id)
        .order_by(Department.code.asc(), Staff.staff_code.asc())
    )
    if department_code and department_code != "ALL":
        stmt = stmt.where(Department.code == department_code)
    if role and role != "ALL":
        stmt = stmt.where(Staff.role == role)
    if available_only:
        stmt = stmt.where(Staff.is_available.is_(True))
    if search:
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            (Staff.full_name.ilike(q))
            | (Staff.staff_code.ilike(q))
            | (Staff.qualification.ilike(q))
        )

    rows = db.execute(stmt).all()
    staff_list = [
        {
            "id": s.id,
            "staff_code": s.staff_code,
            "full_name": s.full_name,
            "department_code": d_code,
            "department_name": d_name,
            "role": s.role,
            "qualification": s.qualification,
            "preferred_shift": s.preferred_shift,
            "max_weekly_hours": s.max_weekly_hours,
            "assigned_hours_week": s.assigned_hours_week,
            "remaining_hours_week": max(0, s.max_weekly_hours - s.assigned_hours_week),
            "is_available": s.is_available,
            "leave_status": s.leave_status,
            "cross_trained_departments": s.cross_trained_departments,
        }
        for s, d_code, d_name in rows
    ]

    return {
        "is_synthetic": True,
        "assumption_note": "Staffing ratios and qualification rules are configurable synthetic operational assumptions for demonstration only.",
        "count": len(staff_list),
        "staff": staff_list,
    }


def get_staff_availability_summary(db: Session) -> Dict[str, Any]:
    """Summarize total/available/on-leave staff and upcoming shift gaps."""
    departments = db.scalars(select(Department).order_by(Department.id.asc())).all()
    all_staff = db.scalars(select(Staff)).all()

    total_staff = len(all_staff)
    available_staff = sum(1 for s in all_staff if s.is_available)
    on_leave = total_staff - available_staff

    # Upcoming 3-day window shifts (today .. today+2)
    today = date.today()
    window_end = today + timedelta(days=2)
    upcoming_shifts = db.scalars(
        select(Shift).where(Shift.shift_date >= today, Shift.shift_date <= window_end)
    ).all()
    if len(upcoming_shifts) < 15:
        # Fallback to latest 3 shift dates in DB if calendar advanced near/past end of seeded window
        max_sd = db.scalar(select(func.max(Shift.shift_date)))
        if max_sd:
            upcoming_shifts = db.scalars(
                select(Shift).where(Shift.shift_date >= max_sd - timedelta(days=2))
            ).all()

    shift_ids = [sh.id for sh in upcoming_shifts]
    assigned_counts: Dict[int, int] = defaultdict(int)
    assigned_staff_ids: set[int] = set()
    if shift_ids:
        assigns = db.scalars(
            select(StaffAssignment).where(
                StaffAssignment.shift_id.in_(shift_ids),
                StaffAssignment.assignment_status == "Confirmed",
            )
        ).all()
        for a in assigns:
            assigned_counts[a.shift_id] += 1
            assigned_staff_ids.add(a.staff_id)

    dept_summary: List[Dict[str, Any]] = []
    total_required_slots = 0
    total_filled_slots = 0
    upcoming_gaps: List[Dict[str, Any]] = []

    for dept in departments:
        d_staff = [s for s in all_staff if s.department_id == dept.id]
        d_avail = sum(1 for s in d_staff if s.is_available)
        d_shifts = [sh for sh in upcoming_shifts if sh.department_id == dept.id]
        d_req = sum(sh.required_staff for sh in d_shifts)
        d_filled = sum(min(sh.required_staff, assigned_counts.get(sh.id, 0)) for sh in d_shifts)
        d_gap = max(0, d_req - d_filled)
        total_required_slots += d_req
        total_filled_slots += d_filled

        for sh in d_shifts:
            got = assigned_counts.get(sh.id, 0)
            if got < sh.required_staff:
                upcoming_gaps.append(
                    {
                        "shift_id": sh.id,
                        "shift_date": sh.shift_date.isoformat(),
                        "department_code": dept.code,
                        "department_name": dept.name,
                        "shift_type": sh.shift_type,
                        "required_staff": sh.required_staff,
                        "assigned_staff": got,
                        "gap": sh.required_staff - got,
                        "required_qualification": sh.required_qualification,
                    }
                )

        dept_summary.append(
            {
                "department_code": dept.code,
                "department_name": dept.name,
                "total_staff": len(d_staff),
                "available_staff": d_avail,
                "on_leave": len(d_staff) - d_avail,
                "required_slots_next_72h": d_req,
                "filled_slots_next_72h": d_filled,
                "staffing_gap_next_72h": d_gap,
                "coverage_pct": round((d_filled / max(1, d_req)) * 100.0, 1),
            }
        )

    total_gap = max(0, total_required_slots - total_filled_slots)
    return {
        "is_synthetic": True,
        "assumption_note": "Minimum staffing thresholds and role eligibility rules are configurable synthetic operational assumptions.",
        "summary": {
            "total_staff": total_staff,
            "available_staff": available_staff,
            "currently_assigned": len(assigned_staff_ids),
            "on_leave": on_leave,
            "required_slots_72h": total_required_slots,
            "filled_slots_72h": total_filled_slots,
            "total_staffing_gap": total_gap,
            "shift_coverage_pct": round((total_filled_slots / max(1, total_required_slots)) * 100.0, 1),
        },
        "departments": dept_summary,
        "upcoming_gaps": upcoming_gaps,
    }


def get_shifts_schedule(
    db: Session,
    days: int = 7,
    department_code: Optional[str] = None,
) -> Dict[str, Any]:
    """Return shift slots and assigned staff details for the upcoming/recent schedule window."""
    max_date = db.scalar(select(func.max(Shift.shift_date))) or date.today()
    start_date = max_date - timedelta(days=max(1, days - 1))

    stmt = (
        select(Shift, Department.code.label("dept_code"), Department.name.label("dept_name"))
        .join(Department, Shift.department_id == Department.id)
        .where(Shift.shift_date >= start_date)
        .order_by(Shift.shift_date.asc(), Department.code.asc(), Shift.shift_type.asc())
    )
    if department_code and department_code != "ALL":
        stmt = stmt.where(Department.code == department_code)

    shift_rows = db.execute(stmt).all()
    shift_ids = [sh.id for sh, _, _ in shift_rows]

    assign_map: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    if shift_ids:
        a_rows = db.execute(
            select(StaffAssignment, Staff)
            .join(Staff, StaffAssignment.staff_id == Staff.id)
            .where(StaffAssignment.shift_id.in_(shift_ids))
        ).all()
        for assign, staff in a_rows:
            assign_map[assign.shift_id].append(
                {
                    "staff_id": staff.id,
                    "staff_code": staff.staff_code,
                    "full_name": staff.full_name,
                    "role": staff.role,
                    "qualification": staff.qualification,
                    "assignment_status": assign.assignment_status,
                    "is_proposed": assign.is_proposed,
                }
            )

    shifts = []
    for sh, d_code, d_name in shift_rows:
        assigned = assign_map.get(sh.id, [])
        confirmed_cnt = sum(1 for a in assigned if a["assignment_status"] == "Confirmed")
        shifts.append(
            {
                "id": sh.id,
                "shift_date": sh.shift_date.isoformat(),
                "department_code": d_code,
                "department_name": d_name,
                "shift_type": sh.shift_type,
                "duration_hours": sh.duration_hours,
                "required_staff": sh.required_staff,
                "assigned_count": confirmed_cnt,
                "gap": max(0, sh.required_staff - confirmed_cnt),
                "required_qualification": sh.required_qualification,
                "assigned_staff": assigned,
            }
        )

    return {
        "is_synthetic": True,
        "start_date": start_date.isoformat(),
        "end_date": max_date.isoformat(),
        "shifts": shifts,
    }
