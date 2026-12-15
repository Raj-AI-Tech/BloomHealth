"""Non-mutating Crisis Simulation service connected to backend forecasting, inventory & OR-Tools."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import InventoryItem, InventoryUsage, SimulationRun
from app.services.bed_service import get_bed_forecasts
from app.services.inventory_service import _get_admission_demand_multiplier
from app.services.optimization_service import _load_optimization_inputs
from intelligence.optimization.resource_optimizer import optimize_staff_allocation
from intelligence.simulation.crisis_simulator import run_crisis_simulation


def execute_crisis_simulation(db: Session, params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Build an isolated snapshot of current hospital operational state and run crisis simulation.
    Operational tables (beds, staff, inventory, forecasts, alerts) are NEVER modified.
    """
    bed_fc = get_bed_forecasts(db)
    dept_snapshot = []
    for d in bed_fc["departments"]:
        h24 = d["horizons"]["24h"]
        dept_snapshot.append(
            {
                "code": d["department_code"],
                "name": d["department_name"],
                "occupied_beds": d["occupied_beds"],
                "operational_capacity": d["operational_capacity"],
                "forecast_24h_admissions": h24["expected_admissions"],
                "expected_discharges": h24["expected_discharges"],
                "warning_occupancy_pct": d["warning_threshold_pct"],
                "critical_occupancy_pct": d["critical_threshold_pct"],
            }
        )

    # Inventory snapshot
    items = db.scalars(select(InventoryItem).order_by(InventoryItem.item_code.asc())).all()
    usage_rows = db.execute(
        select(InventoryUsage.item_id, InventoryUsage.quantity_used).order_by(
            InventoryUsage.item_id.asc(), InventoryUsage.usage_date.asc()
        )
    ).all()
    usage_by_item: Dict[int, List[float]] = defaultdict(list)
    for item_id, qty in usage_rows:
        usage_by_item[item_id].append(float(qty))

    inv_snapshot = [
        {
            "id": it.id,
            "item_code": it.item_code,
            "name": it.name,
            "category": it.category,
            "unit": it.unit,
            "current_stock": it.current_stock,
            "avg_daily_usage": it.avg_daily_usage,
            "min_stock_threshold": it.min_stock_threshold,
            "safety_stock": it.safety_stock,
            "target_stock": it.target_stock,
            "supplier_lead_time_days": it.supplier_lead_time_days,
            "primary_department": it.primary_department,
            "usage_history": usage_by_item.get(it.id, []),
        }
        for it in items
    ]

    # Staffing & baseline optimization snapshot
    opt_inputs = _load_optimization_inputs(db, horizon_days=3)
    baseline_opt = optimize_staff_allocation(
        staff_records=opt_inputs["staff_records"],
        shift_slots=opt_inputs["shift_slots"],
        existing_assignments=opt_inputs["existing_assignments"],
        allow_slack=True,
    )

    baseline_state = {
        "departments": dept_snapshot,
        "inventory": inv_snapshot,
        "baseline_demand_multiplier": _get_admission_demand_multiplier(db),
        "staff": opt_inputs["staff_records"],
        "shifts": opt_inputs["shift_slots"],
        "assignments": opt_inputs["existing_assignments"],
        "baseline_optimization": baseline_opt,
    }

    sim_result = run_crisis_simulation(baseline_state, params)

    # Log simulation run cleanly in simulation_runs audit table
    max_sim_id = db.scalar(select(func.max(SimulationRun.id))) or 0
    run_code = f"SIM-{max_sim_id + 101}"
    scenario_name = str(params.get("scenario_name") or "Crisis Scenario")

    sim_log = SimulationRun(
        run_code=run_code,
        scenario_name=scenario_name,
        parameters_json=json.dumps(params),
        results_json=json.dumps(sim_result["comparison"]),
        created_at=datetime.now(timezone.utc),
    )
    db.add(sim_log)
    db.commit()

    sim_result["run_code"] = run_code
    sim_result["scenario_name"] = scenario_name
    return sim_result


def list_simulation_history(db: Session, limit: int = 10) -> List[Dict[str, Any]]:
    """Return recent crisis simulation runs."""
    rows = db.scalars(
        select(SimulationRun).order_by(SimulationRun.created_at.desc(), SimulationRun.id.desc()).limit(limit)
    ).all()
    return [
        {
            "id": r.id,
            "run_code": r.run_code,
            "scenario_name": r.scenario_name,
            "parameters": json.loads(r.parameters_json),
            "comparison": json.loads(r.results_json),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
