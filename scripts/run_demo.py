"""Run a complete backend verification check of DB, ML forecast, optimization, and crisis simulation."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.database.connection import SessionLocal
from app.database.seed import seed_database
from app.services.dashboard_service import get_dashboard_overview
from app.services.optimization_service import run_and_save_optimization
from app.services.simulation_service import execute_crisis_simulation


def main() -> None:
    db = SessionLocal()
    try:
        seed_database(db)
        dash = get_dashboard_overview(db)
        print("Dashboard KPIs:", dash["kpis"])
        opt = run_and_save_optimization(db, scenario_label="CLI Verification Run")
        print("OR-Tools Status:", opt["status"], "| Unfilled:", opt["unfilled_before"], "->", opt["unfilled_after"])
        sim = execute_crisis_simulation(db, {
            "scenario_name": "CLI +30% Surge Check",
            "admission_increase_pct": 30.0,
            "emergency_surge_pct": 40.0,
            "bed_capacity_reduction_pct": 5.0,
            "staff_unavailable_pct": 15.0,
            "supplier_delay_days": 4,
        })
        print("Crisis Sim Comparison:", sim["comparison"])
    finally:
        db.close()


if __name__ == "__main__":
    main()
