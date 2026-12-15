"""Google OR-Tools CP-SAT constrained hospital resource & staff allocation optimizer."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Dict, List, Set, Tuple

from ortools.sat.python import cp_model


def is_staff_eligible_for_shift(staff: Dict[str, Any], shift: Dict[str, Any]) -> bool:
    """
    Enforce strict qualification, availability, and department/cross-training rules.
    Never treats staff with incompatible qualifications as interchangeable.
    """
    if not staff.get("is_available", False):
        return False
    if str(staff.get("leave_status", "Active")).lower() != "active":
        return False

    staff_dept = str(staff["department_code"])
    shift_dept = str(shift["department_code"])
    staff_qual = str(staff["qualification"])
    req_qual = str(shift["required_qualification"])

    if staff_dept == shift_dept and staff_qual == req_qual:
        return True

    cross_depts = {
        d.strip()
        for d in str(staff.get("cross_trained_departments", "")).split(",")
        if d.strip()
    }
    if shift_dept in cross_depts and staff_qual.startswith("RN-") and req_qual.startswith("RN-"):
        return True

    return False


def optimize_staff_allocation(
    staff_records: List[Dict[str, Any]],
    shift_slots: List[Dict[str, Any]],
    existing_assignments: List[Dict[str, Any]],
    allow_slack: bool = True,
    max_solve_seconds: float = 1.5,
) -> Dict[str, Any]:
    """
    Solve a constrained shift-allocation problem using Google OR-Tools CP-SAT.

    Hard constraints (never violated):
      1. Leave & availability respected.
      2. Role/qualification & department/cross-training eligibility respected.
      3. At most 1 shift per staff member per calendar day.
      4. Mandatory rest: Night shift on day D prohibits Morning shift on day D+1.
      5. Weekly working-hour cap (max_weekly_hours) respected.

    Objective (when feasible):
      - Minimize unfilled shift gaps (weight 10,000)
      - Minimize disrupting existing confirmed assignments (weight 35)
      - Respect shift preferences (weight 12) and cross-dept moves (weight 18)
      - Minimize cost / workload imbalance (weight 5)
    """
    if not shift_slots:
        return {
            "status": "Infeasible",
            "feasible": False,
            "objective_value": None,
            "unfilled_before": 0,
            "unfilled_after": 0,
            "reassignments_count": 0,
            "proposed_assignments": [],
            "changed_assignments": [],
            "unfilled_slots": [],
            "department_comparison": [],
            "constraint_violations": ["No shift slots provided for optimization window."],
            "explanation": "Cannot run optimization because no upcoming shift slots exist in the selected horizon.",
        }

    # Index existing confirmed assignments
    existing_pairs: Set[Tuple[int, int]] = {
        (int(a["staff_id"]), int(a["shift_id"])) for a in existing_assignments
    }
    staff_by_id = {int(s["id"]): s for s in staff_records}
    shift_by_id = {int(sh["id"]): sh for sh in shift_slots}

    existing_count_by_shift: Dict[int, int] = defaultdict(int)
    for st_id, sh_id in existing_pairs:
        if sh_id in shift_by_id and st_id in staff_by_id:
            # Count only valid existing assignments against requirements
            if is_staff_eligible_for_shift(staff_by_id[st_id], shift_by_id[sh_id]):
                existing_count_by_shift[sh_id] += 1

    unfilled_before = sum(
        max(0, int(sh["required_staff"]) - existing_count_by_shift.get(int(sh["id"]), 0))
        for sh in shift_slots
    )

    model = cp_model.CpModel()
    x: Dict[Tuple[int, int], cp_model.IntVar] = {}
    eligible_shifts_for_staff: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    eligible_staff_for_shift: Dict[int, List[Dict[str, Any]]] = defaultdict(list)

    for s in staff_records:
        s_id = int(s["id"])
        for sh in shift_slots:
            sh_id = int(sh["id"])
            if is_staff_eligible_for_shift(s, sh):
                var = model.NewBoolVar(f"x_{s_id}_{sh_id}")
                x[(s_id, sh_id)] = var
                eligible_shifts_for_staff[s_id].append(sh)
                eligible_staff_for_shift[sh_id].append(s)

    # Hard constraint 1 & 2 already enforced via variable creation.
    # Hard constraint 3: At most 1 shift per day per staff member.
    for s in staff_records:
        s_id = int(s["id"])
        shifts_by_date: Dict[date, List[int]] = defaultdict(list)
        for sh in eligible_shifts_for_staff[s_id]:
            sh_date = sh["shift_date"]
            if isinstance(sh_date, str):
                sh_date = date.fromisoformat(sh_date)
            shifts_by_date[sh_date].append(int(sh["id"]))

        for _d, sh_ids in shifts_by_date.items():
            if len(sh_ids) > 1:
                model.Add(cp_model.LinearExpr.Sum([x[(s_id, sh_id)] for sh_id in sh_ids]) <= 1)

        # Hard constraint 4: Rest rule — Night on day D blocks Morning on day D+1
        sorted_dates = sorted(shifts_by_date.keys())
        for d in sorted_dates:
            next_d = d + timedelta(days=1)
            night_ids = [
                int(sh["id"])
                for sh in eligible_shifts_for_staff[s_id]
                if (sh["shift_date"] if isinstance(sh["shift_date"], date) else date.fromisoformat(sh["shift_date"])) == d
                and sh["shift_type"] == "Night"
            ]
            morning_next_ids = [
                int(sh["id"])
                for sh in eligible_shifts_for_staff[s_id]
                if (sh["shift_date"] if isinstance(sh["shift_date"], date) else date.fromisoformat(sh["shift_date"])) == next_d
                and sh["shift_type"] == "Morning"
            ]
            if night_ids and morning_next_ids:
                model.Add(
                    cp_model.LinearExpr.Sum(
                        [x[(s_id, nid)] for nid in night_ids]
                        + [x[(s_id, mid)] for mid in morning_next_ids]
                    )
                    <= 1
                )

        # Hard constraint 5: Max weekly hours across every 7-day rolling window
        # For a 1..7 day planning window, sum of shift durations <= max_weekly_hours
        all_sh = eligible_shifts_for_staff[s_id]
        if all_sh:
            # Group by ISO week or full horizon if <= 7 days
            by_week: Dict[Tuple[int, int], List[Dict[str, Any]]] = defaultdict(list)
            for sh in all_sh:
                sh_d = sh["shift_date"] if isinstance(sh["shift_date"], date) else date.fromisoformat(sh["shift_date"])
                iso = sh_d.isocalendar()
                by_week[(iso.year, iso.week)].append(sh)

            max_hrs = int(s.get("max_weekly_hours", 40))
            prior_by_week = s.get("prior_week_hours", {})
            for wk_key, week_shifts in by_week.items():
                wk_str = f"{wk_key[0]}-W{wk_key[1]:02d}"
                prior_hrs = int(prior_by_week.get(wk_str, 0))
                remaining_hrs = max(0, max_hrs - prior_hrs)
                week_vars = [x[(s_id, int(sh["id"]))] for sh in week_shifts]
                week_hours = [int(sh["duration_hours"]) for sh in week_shifts]
                model.Add(
                    cp_model.LinearExpr.WeightedSum(week_vars, week_hours)
                    <= remaining_hrs
                )

    # Shift coverage constraints & slack variables
    unfilled_vars: Dict[int, cp_model.IntVar] = {}
    for sh in shift_slots:
        sh_id = int(sh["id"])
        req = int(sh["required_staff"])
        assigned_vars = [x[(int(s["id"]), sh_id)] for s in eligible_staff_for_shift[sh_id]]
        if allow_slack:
            u_var = model.NewIntVar(0, req, f"unfilled_{sh_id}")
            unfilled_vars[sh_id] = u_var
            if assigned_vars:
                assigned_sum = cp_model.LinearExpr.Sum(assigned_vars)
                model.Add(assigned_sum + u_var >= req)
                # Avoid over-staffing beyond requirement unless needed (keep exact req)
                model.Add(assigned_sum <= req)
            else:
                model.Add(u_var == req)
        else:
            if not assigned_vars:
                # Immediately infeasible: zero qualified staff for required shift
                return _build_infeasible_report(
                    staff_records, shift_slots, existing_count_by_shift, unfilled_before,
                    reason=f"Shift {sh['department_code']} {sh['shift_type']} on {sh['shift_date']} requires {req} staff with qualification '{sh['required_qualification']}', but 0 eligible staff are available."
                )
            assigned_sum = cp_model.LinearExpr.Sum(assigned_vars)
            model.Add(assigned_sum >= req)
            model.Add(assigned_sum <= req)

    # Build objective function
    obj_vars: List[cp_model.IntVar] = []
    obj_coeffs: List[int] = []
    for _sh_id, u_var in unfilled_vars.items():
        obj_vars.append(u_var)
        obj_coeffs.append(10000)

    for (s_id, sh_id), var in x.items():
        s = staff_by_id[s_id]
        sh = shift_by_id[sh_id]
        is_existing = (s_id, sh_id) in existing_pairs
        obj_vars.append(var)
        # Prefer keeping existing assignments (reward keeping via negative cost)
        if is_existing:
            obj_coeffs.append(-40)
        else:
            # Small cost for creating a new assignment / reassignment
            cross_dept_penalty = 20 if str(s["department_code"]) != str(sh["department_code"]) else 0
            pref_penalty = 10 if str(s.get("preferred_shift")) != str(sh["shift_type"]) else 0
            cost_penalty = (round(float(s.get("hourly_cost_index", 1.0)) * 5))
            obj_coeffs.append(12 + cross_dept_penalty + pref_penalty + cost_penalty)

    model.Minimize(cp_model.LinearExpr.WeightedSum(obj_vars, obj_coeffs))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = max_solve_seconds
    solver.parameters.num_search_workers = 1
    solver.parameters.relative_gap_limit = 0.01
    solver.parameters.random_seed = 42
    status_code = solver.Solve(model)

    if status_code not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return _build_infeasible_report(
            staff_records, shift_slots, existing_count_by_shift, unfilled_before,
            reason="Hard constraints (available qualified staff, weekly hour limits, and rest rules) cannot satisfy all required shift minimums simultaneously."
        )

    # Extract proposed assignments
    proposed_assignments: List[Dict[str, Any]] = []
    proposed_pairs: Set[Tuple[int, int]] = set()
    proposed_count_by_shift: Dict[int, int] = defaultdict(int)

    for (s_id, sh_id), var in x.items():
        if solver.Value(var) == 1:
            s = staff_by_id[s_id]
            sh = shift_by_id[sh_id]
            proposed_pairs.add((s_id, sh_id))
            proposed_count_by_shift[sh_id] += 1
            was_existing = (s_id, sh_id) in existing_pairs
            is_cross_dept = str(s["department_code"]) != str(sh["department_code"])
            proposed_assignments.append(
                {
                    "staff_id": s_id,
                    "staff_code": s["staff_code"],
                    "staff_name": s["full_name"],
                    "home_department": s["department_code"],
                    "qualification": s["qualification"],
                    "shift_id": sh_id,
                    "shift_date": str(sh["shift_date"]),
                    "department_code": sh["department_code"],
                    "shift_type": sh["shift_type"],
                    "duration_hours": int(sh["duration_hours"]),
                    "change_type": "Retained" if was_existing else ("Cross-Dept Reassignment" if is_cross_dept else "Newly Assigned"),
                }
            )

    # Compute side-by-side changes
    changed_assignments: List[Dict[str, Any]] = []
    for item in proposed_assignments:
        if item["change_type"] != "Retained":
            changed_assignments.append(item)

    removed_count = sum(
        1 for pair in existing_pairs
        if pair[1] in shift_by_id and pair not in proposed_pairs
    )
    reassignments_count = len(changed_assignments) + removed_count

    unfilled_slots: List[Dict[str, Any]] = []
    unfilled_after = 0
    for sh in shift_slots:
        sh_id = int(sh["id"])
        req = int(sh["required_staff"])
        got = proposed_count_by_shift.get(sh_id, 0)
        gap = max(0, req - got)
        if gap > 0:
            unfilled_after += gap
            eligible_cnt = len(eligible_staff_for_shift[sh_id])
            unfilled_slots.append(
                {
                    "shift_id": sh_id,
                    "shift_date": str(sh["shift_date"]),
                    "department_code": sh["department_code"],
                    "shift_type": sh["shift_type"],
                    "required_staff": req,
                    "assigned_staff": got,
                    "gap": gap,
                    "eligible_pool_size": eligible_cnt,
                    "reason": (
                        f"Only {eligible_cnt} eligible qualified staff could be scheduled without violating weekly hour caps, daily single-shift limits, or Night-to-Morning rest rules."
                    ),
                }
            )

    # Department-level before vs after comparison
    dept_stats: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"required": 0, "before_assigned": 0, "after_assigned": 0, "before_gap": 0, "after_gap": 0}
    )
    for sh in shift_slots:
        sh_id = int(sh["id"])
        d_code = str(sh["department_code"])
        req = int(sh["required_staff"])
        bef = min(req, existing_count_by_shift.get(sh_id, 0))
        aft = min(req, proposed_count_by_shift.get(sh_id, 0))
        dept_stats[d_code]["required"] += req
        dept_stats[d_code]["before_assigned"] += bef
        dept_stats[d_code]["after_assigned"] += aft
        dept_stats[d_code]["before_gap"] += max(0, req - bef)
        dept_stats[d_code]["after_gap"] += max(0, req - aft)

    dept_comparison = [
        {"department_code": d_code, **vals}
        for d_code, vals in sorted(dept_stats.items())
    ]

    if unfilled_after == 0:
        final_status = "Optimal" if status_code == cp_model.OPTIMAL else "Feasible"
        explanation = (
            f"OR-Tools CP-SAT found a {final_status.lower()} allocation resolving all {unfilled_before} "
            f"unfilled shift slot(s) with {len(changed_assignments)} proposed assignment adjustment(s) "
            f"and zero hard constraint violations (qualifications, rest periods, leave, and weekly hour limits respected)."
        )
    else:
        final_status = "Partial (Capacity Deficit)"
        explanation = (
            f"OR-Tools CP-SAT reduced unfilled slots from {unfilled_before} to {unfilled_after} using "
            f"{len(changed_assignments)} proposed adjustment(s), while strictly honoring all qualification, "
            f"leave, rest, and weekly-hour constraints. {unfilled_after} slot(s) remain unfilled and require "
            f"administrator review (e.g., authorized overtime or agency pool)."
        )

    return {
        "status": final_status,
        "feasible": unfilled_after == 0,
        "objective_value": round(float(solver.ObjectiveValue()), 2),
        "unfilled_before": unfilled_before,
        "unfilled_after": unfilled_after,
        "reassignments_count": reassignments_count,
        "proposed_assignments": proposed_assignments,
        "changed_assignments": changed_assignments,
        "unfilled_slots": unfilled_slots,
        "department_comparison": dept_comparison,
        "constraint_violations": [
            f"{u['department_code']} {u['shift_type']} ({u['shift_date']}): {u['gap']} unfilled slot(s) — {u['reason']}"
            for u in unfilled_slots
        ],
        "explanation": explanation,
    }


def _build_infeasible_report(
    staff_records: List[Dict[str, Any]],
    shift_slots: List[Dict[str, Any]],
    existing_count_by_shift: Dict[int, int],
    unfilled_before: int,
    reason: str,
) -> Dict[str, Any]:
    """Generate an honest diagnostic report when strict feasibility cannot be achieved."""
    dept_stats: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"required": 0, "before_assigned": 0, "after_assigned": 0, "before_gap": 0, "after_gap": 0}
    )
    unfilled_slots = []
    for sh in shift_slots:
        sh_id = int(sh["id"])
        d_code = str(sh["department_code"])
        req = int(sh["required_staff"])
        bef = min(req, existing_count_by_shift.get(sh_id, 0))
        dept_stats[d_code]["required"] += req
        dept_stats[d_code]["before_assigned"] += bef
        dept_stats[d_code]["after_assigned"] += bef
        dept_stats[d_code]["before_gap"] += max(0, req - bef)
        dept_stats[d_code]["after_gap"] += max(0, req - bef)
        if req - bef > 0:
            unfilled_slots.append(
                {
                    "shift_id": sh_id,
                    "shift_date": str(sh["shift_date"]),
                    "department_code": d_code,
                    "shift_type": sh["shift_type"],
                    "required_staff": req,
                    "assigned_staff": bef,
                    "gap": req - bef,
                    "eligible_pool_size": sum(1 for s in staff_records if is_staff_eligible_for_shift(s, sh)),
                    "reason": "Strict feasibility violated: insufficient qualified staff within hour/rest bounds.",
                }
            )

    return {
        "status": "Infeasible",
        "feasible": False,
        "objective_value": None,
        "unfilled_before": unfilled_before,
        "unfilled_after": unfilled_before,
        "reassignments_count": 0,
        "proposed_assignments": [],
        "changed_assignments": [],
        "unfilled_slots": unfilled_slots,
        "department_comparison": [{"department_code": k, **v} for k, v in sorted(dept_stats.items())],
        "constraint_violations": [reason],
        "explanation": f"No feasible solution found under strict constraints: {reason} Administrators should review leave schedules, cross-training coverage, or external staffing options.",
    }
