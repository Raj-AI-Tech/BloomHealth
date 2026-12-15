"""OR-Tools optimization, crisis simulator, and reports routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import require_demo_admin
from app.database.connection import get_db
from app.models import User
from app.schemas.common import OptimizationRunRequest, SimulationRunRequest
from app.services.optimization_service import (
    get_optimization_run,
    list_optimization_runs,
    run_and_save_optimization,
)
from app.services.report_service import generate_report_csv, get_reports_summary
from app.services.simulation_service import (
    execute_crisis_simulation,
    list_simulation_history,
)

router = APIRouter(tags=["Optimization, Simulation & Reports"])


@router.post("/optimization/run")
def run_optimization(
    payload: OptimizationRunRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_demo_admin),
):
    """Execute Google OR-Tools CP-SAT staffing optimization and return before/after plan."""
    return run_and_save_optimization(
        db=db,
        scenario_label=payload.scenario_label,
        horizon_days=payload.horizon_days,
        allow_slack=payload.allow_slack,
        apply_proposed=payload.apply_proposed,
    )


@router.get("/optimization/runs")
def read_optimization_runs(limit: int = Query(default=10, ge=1, le=50), db: Session = Depends(get_db)):
    """List recent persisted optimization runs."""
    return {"runs": list_optimization_runs(db, limit=limit)}


@router.get("/optimization/{run_id}")
def read_optimization_run(run_id: int, db: Session = Depends(get_db)):
    """Retrieve a specific OR-Tools optimization run by ID."""
    run = get_optimization_run(db, run_id=run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Optimization run not found.")
    return run


@router.post("/simulation/run")
def run_simulation(
    payload: SimulationRunRequest,
    db: Session = Depends(get_db),
):
    """Run non-mutating crisis simulation across admissions, beds, staff, inventory & OR-Tools."""
    return execute_crisis_simulation(db, payload.model_dump())


@router.get("/simulation/history")
def read_simulation_history(limit: int = Query(default=10, ge=1, le=50), db: Session = Depends(get_db)):
    """List recent simulation experiments."""
    return {"runs": list_simulation_history(db, limit=limit)}


@router.get("/reports/summary")
def read_reports_summary(
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
):
    """Return comprehensive operational report data."""
    return get_reports_summary(db, days=days)


@router.get("/reports/export")
def export_report_csv(
    report_type: str = Query(default="summary", pattern="^(summary|admissions|inventory|beds)$"),
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
):
    """Export operational report data as a downloadable CSV file."""
    csv_content = generate_report_csv(db, report_type=report_type, days=days)
    filename = f"bloomhealth_{report_type}_report.csv"
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
