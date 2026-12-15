"""Non-mutating Hospital Crisis Simulator connected to real forecasting, inventory & OR-Tools logic."""

from __future__ import annotations

import copy
from typing import Any, Dict, List

from intelligence.inventory_prediction.inventory_forecaster import forecast_inventory_item
from intelligence.optimization.resource_optimizer import optimize_staff_allocation


def run_crisis_simulation(
    baseline_state: Dict[str, Any],
    params: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Simulate an operational crisis on an isolated deep copy of current hospital state.
    Never modifies persistent database records.

    Supported params:
      - admission_increase_pct: float (-20 to +100)
      - emergency_surge_pct: float (0 to +150)
      - bed_capacity_reduction_pct: float (0 to +50)
      - staff_unavailable_pct: float (0 to +60)
      - supplier_delay_days: int (0 to 14)
      - target_department: Optional[str] (department_code or "ALL")
      - department_demand_boost_pct: float (0 to +100)
    """
    state = copy.deepcopy(baseline_state)

    adm_inc = float(params.get("admission_increase_pct", 0.0)) / 100.0
    em_surge = float(params.get("emergency_surge_pct", 0.0)) / 100.0
    bed_red = float(params.get("bed_capacity_reduction_pct", 0.0)) / 100.0
    staff_red = float(params.get("staff_unavailable_pct", 0.0)) / 100.0
    supplier_delay = int(params.get("supplier_delay_days", 0))
    target_dept = params.get("target_department") or "ALL"
    dept_boost = float(params.get("department_demand_boost_pct", 0.0)) / 100.0

    # 1. Baseline vs Simulated Department Bed & Admission Calculations
    normal_dept_rows: List[Dict[str, Any]] = []
    crisis_dept_rows: List[Dict[str, Any]] = []

    normal_total_adm = 0.0
    crisis_total_adm = 0.0
    normal_total_cap = 0
    crisis_total_cap = 0
    normal_total_proj_occ = 0.0
    crisis_total_proj_occ = 0.0

    simulated_alerts: List[Dict[str, Any]] = []
    simulated_recommendations: List[Dict[str, Any]] = []

    for dept in state["departments"]:
        d_code = dept["code"]
        d_name = dept["name"]
        occupied = int(dept["occupied_beds"])
        op_cap = int(dept["operational_capacity"])
        expected_adm = float(dept["forecast_24h_admissions"])
        expected_discharges = float(dept["expected_discharges"])

        # Normal projection
        norm_proj = max(0.0, occupied + expected_adm - expected_discharges)
        norm_occ_pct = round((norm_proj / max(1, op_cap)) * 100.0, 1)
        norm_gap = max(0.0, round(norm_proj - op_cap, 1))

        normal_total_adm += expected_adm
        normal_total_cap += op_cap
        normal_total_proj_occ += norm_proj

        normal_dept_rows.append(
            {
                "department_code": d_code,
                "department_name": d_name,
                "operational_capacity": op_cap,
                "expected_admissions": round(expected_adm, 1),
                "projected_occupancy": round(norm_proj, 1),
                "projected_occupancy_pct": norm_occ_pct,
                "bed_gap": norm_gap,
            }
        )

        # Crisis projection
        mult = 1.0 + adm_inc
        if d_code == "EMERG":
            mult += em_surge
        if target_dept == d_code:
            mult += dept_boost
        mult = max(0.0, mult)

        sim_adm = round(max(0.0, expected_adm * mult), 1)
        sim_cap = max(1, (round(op_cap * (1.0 - bed_red))))
        sim_proj = max(0.0, occupied + sim_adm - expected_discharges)
        sim_occ_pct = round((sim_proj / max(1, sim_cap)) * 100.0, 1)
        sim_gap = max(0.0, round(sim_proj - sim_cap, 1))

        crisis_total_adm += sim_adm
        crisis_total_cap += sim_cap
        crisis_total_proj_occ += sim_proj

        crisis_dept_rows.append(
            {
                "department_code": d_code,
                "department_name": d_name,
                "operational_capacity": sim_cap,
                "expected_admissions": sim_adm,
                "projected_occupancy": round(sim_proj, 1),
                "projected_occupancy_pct": sim_occ_pct,
                "bed_gap": sim_gap,
            }
        )

        warn_thresh = float(dept.get("warning_occupancy_pct", 85.0))
        crit_thresh = float(dept.get("critical_occupancy_pct", 95.0))
        if sim_gap > 0 or sim_occ_pct >= crit_thresh:
            simulated_alerts.append(
                {
                    "severity": "Critical",
                    "category": "Bed Capacity",
                    "department": d_name,
                    "title": f"[SIMULATED] {d_name} bed deficit / critical saturation ({sim_occ_pct}%)",
                    "evidence": f"{occupied} occupied + {sim_adm} forecast admissions - {expected_discharges} discharges = {sim_proj:.1f} vs {sim_cap} operational beds (gap: {sim_gap:.1f}).",
                }
            )
            simulated_recommendations.append(
                {
                    "severity": "Critical",
                    "department": d_name,
                    "title": f"[SIMULATED] Activate surge capacity review for {d_name}",
                    "calculation": f"Projected {sim_proj:.1f} / {sim_cap} beds ({sim_occ_pct}%)",
                    "suggested_action": "Expedite EVS bed turnover, review planned discharges, and evaluate compatible inter-unit transfers.",
                }
            )
        elif sim_occ_pct >= warn_thresh:
            simulated_alerts.append(
                {
                    "severity": "Warning",
                    "category": "Bed Capacity",
                    "department": d_name,
                    "title": f"[SIMULATED] {d_name} projected occupancy crosses {warn_thresh:.0f}% ({sim_occ_pct}%)",
                    "evidence": f"Projected {sim_proj:.1f} occupied beds out of {sim_cap} operational beds.",
                }
            )

    # 2. Inventory Recalculation tied to simulated demand multiplier + supplier delay
    base_demand_mult = float(state.get("baseline_demand_multiplier", 1.0))
    demand_ratio = crisis_total_adm / max(1.0, normal_total_adm)
    normal_inv_risks = 0
    crisis_inv_risks = 0
    critical_inv_items: List[Dict[str, Any]] = []

    for item in state["inventory"]:
        norm_fc = forecast_inventory_item(
            item,
            item.get("usage_history", []),
            demand_multiplier=base_demand_mult,
            supplier_delay_days=0,
        )
        if norm_fc["stock_status"] in ("Low", "Critical"):
            normal_inv_risks += 1

        sim_fc = forecast_inventory_item(
            item,
            item.get("usage_history", []),
            demand_multiplier=base_demand_mult * demand_ratio,
            supplier_delay_days=supplier_delay,
        )
        if sim_fc["stock_status"] in ("Low", "Critical"):
            crisis_inv_risks += 1
        if sim_fc["stock_status"] == "Critical":
            critical_inv_items.append(
                {
                    "item_code": sim_fc["item_code"],
                    "name": sim_fc["name"],
                    "current_stock": sim_fc["current_stock"],
                    "predicted_daily_usage": sim_fc["predicted_daily_usage"],
                    "days_remaining": sim_fc["days_remaining"],
                    "effective_lead_time_days": sim_fc["effective_lead_time_days"],
                    "suggested_reorder_qty": sim_fc["suggested_reorder_qty"],
                }
            )

    if critical_inv_items:
        top_names = ", ".join(i["name"] for i in critical_inv_items[:3])
        simulated_alerts.append(
            {
                "severity": "Critical",
                "category": "Inventory",
                "department": "Supply Chain",
                "title": f"[SIMULATED] {len(critical_inv_items)} critical inventory item(s) at depletion risk",
                "evidence": f"With +{supplier_delay}d supplier delay and {demand_ratio:.2f}x demand: {top_names}.",
            }
        )
        simulated_recommendations.append(
            {
                "severity": "Critical",
                "department": "Supply Chain",
                "title": "[SIMULATED] Trigger emergency procurement review for critical consumables",
                "calculation": f"{len(critical_inv_items)} items have days remaining <= effective lead time.",
                "suggested_action": "Initiate secondary supplier expedited orders for listed critical SKUs.",
            }
        )

    # 3. Staffing & OR-Tools Optimization on simulated staff availability & surge requirements
    staff_copy = state["staff"]
    avail_staff = [s for s in staff_copy if s.get("is_available", False)]
    clamped_staff_red = min(1.0, max(0.0, staff_red))
    num_to_disable = min(len(avail_staff), max(0, (round(len(avail_staff) * clamped_staff_red))))
    # Distribute simulated absences across departments round-robin rather than draining one unit
    by_dept: Dict[str, List[Dict[str, Any]]] = {}
    for s in avail_staff:
        by_dept.setdefault(str(s["department_code"]), []).append(s)
    ordered_round_robin: List[Dict[str, Any]] = []
    dept_lists = list(by_dept.values())
    max_len = max((len(lst) for lst in dept_lists), default=0)
    for i in range(max_len):
        for lst in dept_lists:
            if i < len(lst):
                ordered_round_robin.append(lst[i])
    for idx in range(num_to_disable):
        ordered_round_robin[idx]["is_available"] = False
        ordered_round_robin[idx]["leave_status"] = "Simulated Absence"

    shifts_copy = state["shifts"]
    if adm_inc >= 0.20 or em_surge >= 0.20:
        for sh in shifts_copy:
            if sh["department_code"] == "EMERG" and em_surge >= 0.20:
                sh["required_staff"] += 1
            if adm_inc >= 0.20 and sh["shift_type"] != "Night":
                sh["required_staff"] += 1

    baseline_opt = state["baseline_optimization"]
    crisis_opt = optimize_staff_allocation(
        staff_records=staff_copy,
        shift_slots=shifts_copy,
        existing_assignments=state["assignments"],
        allow_slack=True,
    )

    if crisis_opt["unfilled_after"] > 0:
        simulated_alerts.append(
            {
                "severity": "Critical" if crisis_opt["unfilled_after"] >= 4 else "Warning",
                "category": "Staffing",
                "department": "Workforce Operations",
                "title": f"[SIMULATED] {crisis_opt['unfilled_after']} unfilled shift slot(s) after optimization",
                "evidence": crisis_opt["explanation"],
            }
        )
        simulated_recommendations.append(
            {
                "severity": "Warning",
                "department": "Workforce Operations",
                "title": "[SIMULATED] Review cross-department RN reallocation & contingency roster",
                "calculation": f"Unfilled shifts: {crisis_opt['unfilled_after']} (baseline after opt: {baseline_opt['unfilled_after']}).",
                "suggested_action": "Approve proposed OR-Tools reassignments and evaluate contingency pool activation.",
            }
        )

    normal_occ_pct = round((normal_total_proj_occ / max(1, normal_total_cap)) * 100.0, 1)
    crisis_occ_pct = round((crisis_total_proj_occ / max(1, crisis_total_cap)) * 100.0, 1)

    return {
        "is_simulated": True,
        "notice": "Simulated projection on an isolated copy of operational state. No persistent records were modified.",
        "parameters": params,
        "comparison": {
            "normal": {
                "expected_admissions": round(normal_total_adm, 1),
                "operational_beds": normal_total_cap,
                "projected_occupied_beds": round(normal_total_proj_occ, 1),
                "projected_occupancy_pct": normal_occ_pct,
                "capacity_gap": round(max(0.0, normal_total_proj_occ - normal_total_cap), 1),
                "available_staff": len([s for s in baseline_state["staff"] if s.get("is_available")]),
                "staffing_gap_after_opt": baseline_opt["unfilled_after"],
                "inventory_items_at_risk": normal_inv_risks,
            },
            "crisis": {
                "expected_admissions": round(crisis_total_adm, 1),
                "operational_beds": crisis_total_cap,
                "projected_occupied_beds": round(crisis_total_proj_occ, 1),
                "projected_occupancy_pct": crisis_occ_pct,
                "capacity_gap": round(max(0.0, crisis_total_proj_occ - crisis_total_cap), 1),
                "available_staff": len([s for s in staff_copy if s.get("is_available")]),
                "staffing_gap_after_opt": crisis_opt["unfilled_after"],
                "inventory_items_at_risk": crisis_inv_risks,
            },
            "deltas": {
                "admission_delta": round(crisis_total_adm - normal_total_adm, 1),
                "occupancy_pct_delta": round(crisis_occ_pct - normal_occ_pct, 1),
                "capacity_gap_delta": round(
                    max(0.0, crisis_total_proj_occ - crisis_total_cap)
                    - max(0.0, normal_total_proj_occ - normal_total_cap),
                    1,
                ),
                "staffing_gap_delta": crisis_opt["unfilled_after"] - baseline_opt["unfilled_after"],
                "inventory_risk_delta": crisis_inv_risks - normal_inv_risks,
            },
        },
        "department_comparison": [
            {"normal": n, "crisis": c} for n, c in zip(normal_dept_rows, crisis_dept_rows)
        ],
        "critical_inventory_items": critical_inv_items,
        "optimization_summary": {
            "status": crisis_opt["status"],
            "feasible": crisis_opt["feasible"],
            "unfilled_before": crisis_opt["unfilled_before"],
            "unfilled_after": crisis_opt["unfilled_after"],
            "reassignments_count": crisis_opt["reassignments_count"],
            "explanation": crisis_opt["explanation"],
            "changed_assignments": crisis_opt["changed_assignments"][:12],
        },
        "simulated_alerts": simulated_alerts,
        "simulated_recommendations": simulated_recommendations,
    }
