"""Comprehensive tests for ML forecasting, bed projections, inventory calculations, OR-Tools optimization, crisis simulation, and FastAPI endpoints."""

from __future__ import annotations

import asyncio
import copy
import sys
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core.config import TRAINED_MODELS_DIR
from app.database.base import Base
from app.database.connection import get_db
from app.database.seed import seed_database
from app.main import app
from app.models import Bed, Department
from intelligence.data_generation.generator import generate_synthetic_hospital_data
from intelligence.forecasting.admission_forecaster import (
    AdmissionForecasterService,
    train_and_evaluate_forecaster,
)
from intelligence.inventory_prediction.inventory_forecaster import forecast_inventory_item
from intelligence.optimization.resource_optimizer import (
    is_staff_eligible_for_shift,
    optimize_staff_allocation,
)
from intelligence.simulation.crisis_simulator import run_crisis_simulation


# ---------------------------------------------------------------------------
# 1. Admission ML Forecasting Tests
# ---------------------------------------------------------------------------

def test_ml_forecaster_chronological_training_and_prediction(tmp_path: Path):
    dataset = generate_synthetic_hospital_data(seed=42)
    report = train_and_evaluate_forecaster(dataset.admissions, model_dir=tmp_path, random_seed=42)

    assert report["split_strategy"].startswith("Chronological")
    assert report["selected_model_metrics"]["mae"] > 0
    assert report["baseline_metrics"]["mae"] > 0
    assert report["beats_baseline"] is True

    service = AdmissionForecasterService(tmp_path)
    service.load()
    preds = service.predict_horizon(dataset.admissions, horizon_days=3)

    assert len(preds) == 15  # 3 horizons x 5 departments
    for p in preds:
        assert p["predicted_admissions"] >= 0.0
        assert p["lower_bound"] <= p["predicted_admissions"] <= p["upper_bound"]
        assert p["horizon_hours"] in (24, 48, 72)


# ---------------------------------------------------------------------------
# 2. Inventory Prediction Tests
# ---------------------------------------------------------------------------

def test_inventory_calculations_and_zero_usage_edge_case():
    item = {
        "id": 1,
        "item_code": "INV-TEST",
        "name": "Medical Gloves",
        "category": "PPE",
        "unit": "boxes",
        "current_stock": 1200.0,
        "avg_daily_usage": 150.0,
        "min_stock_threshold": 500.0,
        "safety_stock": 450.0,
        "target_stock": 1800.0,
        "supplier_lead_time_days": 4,
    }
    res = forecast_inventory_item(item, usage_history=[150.0] * 30, demand_multiplier=1.0, supplier_delay_days=0)
    assert res["predicted_daily_usage"] == pytest.approx(150.0, rel=1e-2)
    assert res["days_remaining"] == pytest.approx(8.0, rel=1e-2)
    assert res["reorder_point"] == pytest.approx(1050.0, rel=1e-2)
    assert res["suggested_reorder_qty"] == pytest.approx(600.0, rel=1e-2)
    assert res["stock_status"] == "Healthy"

    # Lead time risk when supplier delayed by 5 days (effective lead = 9d > 8d remaining)
    delayed = forecast_inventory_item(item, usage_history=[150.0] * 30, demand_multiplier=1.0, supplier_delay_days=5)
    assert delayed["stock_status"] == "Critical"

    # Zero-usage edge case
    zero_res = forecast_inventory_item(item, usage_history=[0.0] * 14, demand_multiplier=1.0)
    assert zero_res["predicted_daily_usage"] == 0.0
    assert zero_res["days_remaining"] is None


# ---------------------------------------------------------------------------
# 3. Staff & OR-Tools Optimization Tests
# ---------------------------------------------------------------------------

def test_staff_qualification_and_ortools_feasible_vs_infeasible():
    today = date(2026, 12, 15)
    staff = [
        {
            "id": 1, "staff_code": "S1", "full_name": "Nurse One", "department_code": "EMERG",
            "role": "Emergency Nurse", "qualification": "RN-Emergency", "preferred_shift": "Night",
            "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": True,
            "leave_status": "Active", "cross_trained_departments": "", "hourly_cost_index": 1.0,
        },
        {
            "id": 2, "staff_code": "S2", "full_name": "Nurse Two", "department_code": "EMERG",
            "role": "Emergency Nurse", "qualification": "RN-Emergency", "preferred_shift": "Morning",
            "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": True,
            "leave_status": "Active", "cross_trained_departments": "", "hourly_cost_index": 1.0,
        },
        {
            "id": 3, "staff_code": "S3", "full_name": "Tech Unqualified", "department_code": "SURG",
            "role": "Surgical Tech", "qualification": "Tech-Surgical", "preferred_shift": "Night",
            "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": True,
            "leave_status": "Active", "cross_trained_departments": "", "hourly_cost_index": 0.9,
        },
        {
            "id": 4, "staff_code": "S4", "full_name": "Nurse On Leave", "department_code": "EMERG",
            "role": "Emergency Nurse", "qualification": "RN-Emergency", "preferred_shift": "Night",
            "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": False,
            "leave_status": "Approved Leave", "cross_trained_departments": "", "hourly_cost_index": 1.0,
        },
    ]
    shifts = [
        {
            "id": 10, "shift_date": today, "department_code": "EMERG", "shift_type": "Night",
            "duration_hours": 8, "required_staff": 1, "required_qualification": "RN-Emergency",
        },
        {
            "id": 11, "shift_date": today + timedelta(days=1), "department_code": "EMERG", "shift_type": "Morning",
            "duration_hours": 8, "required_staff": 1, "required_qualification": "RN-Emergency",
        },
    ]

    assert is_staff_eligible_for_shift(staff[2], shifts[0]) is False
    assert is_staff_eligible_for_shift(staff[3], shifts[0]) is False

    # Feasible: S1 takes Night day 0, S2 takes Morning day 1 (respects Night -> Morning rest!)
    feasible_res = optimize_staff_allocation(staff, shifts, existing_assignments=[], allow_slack=False)
    assert feasible_res["feasible"] is True
    assert feasible_res["unfilled_after"] == 0
    assigned_pairs = {(a["staff_id"], a["shift_id"]) for a in feasible_res["proposed_assignments"]}
    assert not ((1, 10) in assigned_pairs and (1, 11) in assigned_pairs)  # Rest rule honored

    # Infeasible when S2 is removed (1 nurse cannot work Night D and Morning D+1 under strict mode)
    infeasible_res = optimize_staff_allocation([staff[0], staff[2], staff[3]], shifts, existing_assignments=[], allow_slack=False)
    assert infeasible_res["feasible"] is False
    assert infeasible_res["status"] == "Infeasible"
    assert len(infeasible_res["constraint_violations"]) > 0


# ---------------------------------------------------------------------------
# 4. End-to-End Backend API & Crisis Simulation Tests
# ---------------------------------------------------------------------------

@pytest.fixture()
def api_db_override(tmp_path: Path):
    db_path = tmp_path / "test_bloomhealth.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_database(db)
    db.close()

    def override_get_db():
        s = TestingSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()


def test_api_integration_dashboard_beds_optimization_simulation_and_decisions(api_db_override):
    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # Health
            h = await client.get("/api/health")
            assert h.status_code == 200
            assert h.json()["beds_seeded"] == 200

            # Dashboard matches bed totals
            dash = (await client.get("/api/dashboard")).json()
            assert dash["kpis"]["total_beds"] == 200
            assert dash["kpis"]["total_staff"] == 120
            assert dash["kpis"]["inventory_total"] >= 25

            # Forecasts & bed demand connection
            fc = (await client.get("/api/admissions/forecast")).json()
            assert len(fc["horizon_summary"]) == 3
            bed_fc = (await client.get("/api/beds/forecast")).json()
            assert len(bed_fc["departments"]) == 5

            # Bed status mutation & persistence
            beds = (await client.get("/api/beds")).json()["beds"]
            target_bed = next(b for b in beds if b["status"] == "Available")
            patch_res = await client.patch(
                f"/api/beds/{target_bed['id']}/status",
                json={"status": "Cleaning", "notes": "Test turnover"},
            )
            assert patch_res.status_code == 200
            assert patch_res.json()["status"] == "Cleaning"

            # OR-Tools Optimization endpoint
            opt_res = await client.post(
                "/api/optimization/run",
                json={"scenario_label": "Pytest Opt", "horizon_days": 3, "allow_slack": True},
            )
            assert opt_res.status_code == 200
            opt_data = opt_res.json()
            assert opt_data["unfilled_after"] <= opt_data["unfilled_before"]

            # Crisis simulation must NOT mutate real operational beds or alerts
            before_dash = (await client.get("/api/dashboard")).json()
            sim_res = await client.post(
                "/api/simulation/run",
                json={
                    "scenario_name": "Pytest Surge",
                    "admission_increase_pct": 40.0,
                    "emergency_surge_pct": 50.0,
                    "bed_capacity_reduction_pct": 10.0,
                    "staff_unavailable_pct": 20.0,
                    "supplier_delay_days": 5,
                },
            )
            assert sim_res.status_code == 200
            sim_data = sim_res.json()
            assert sim_data["is_simulated"] is True
            assert sim_data["comparison"]["crisis"]["expected_admissions"] > sim_data["comparison"]["normal"]["expected_admissions"]
            after_dash = (await client.get("/api/dashboard")).json()
            assert after_dash["kpis"]["occupied_beds"] == before_dash["kpis"]["occupied_beds"]
            assert after_dash["kpis"]["operational_beds"] == before_dash["kpis"]["operational_beds"]

            # Recommendation decision persistence
            recs = (await client.get("/api/recommendations")).json()["recommendations"]
            assert len(recs) > 0
            rec_id = recs[0]["id"]
            dec_res = await client.post(
                f"/api/recommendations/{rec_id}/decision",
                json={
                    "decision": "Approved",
                    "reviewer_name": "Dr. Test Admin",
                    "explanation": "Approved for shift coverage.",
                },
            )
            assert dec_res.status_code == 200
            assert dec_res.json()["decision_status"] == "Approved"

            # CSV Export
            csv_res = await client.get("/api/reports/export?report_type=summary")
            assert csv_res.status_code == 200
            assert "BloomHealth Operational Intelligence Report" in csv_res.text

    asyncio.run(_run())
