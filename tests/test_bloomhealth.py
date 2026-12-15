"""Comprehensive tests for ML forecasting, bed projections, inventory calculations, OR-Tools optimization, crisis simulation, and FastAPI endpoints."""

from __future__ import annotations

import asyncio
import sys
from datetime import date, timedelta
from pathlib import Path

import httpx
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.database.base import Base
from app.database.connection import get_db
from app.database.seed import seed_database
from app.main import app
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

    # Empty history guard
    empty_preds = service.predict_horizon(
        pd.DataFrame(columns=["admission_date", "department_code", "admission_count", "emergency_count"]),
        horizon_days=3,
    )
    assert empty_preds == []


# ---------------------------------------------------------------------------
# 2. Inventory Prediction Tests
# ---------------------------------------------------------------------------

def test_inventory_calculations_and_edge_cases():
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

    # Zero-stock edge case (negative stock clamped to 0)
    zero_stock = forecast_inventory_item({**item, "current_stock": -5.0}, usage_history=[100.0] * 14)
    assert zero_stock["current_stock"] == 0.0
    assert zero_stock["stock_status"] == "Critical"

    # Zero-usage edge case
    zero_res = forecast_inventory_item(item, usage_history=[0.0] * 14, demand_multiplier=1.0)
    assert zero_res["predicted_daily_usage"] == 0.0
    assert zero_res["days_remaining"] is None


# ---------------------------------------------------------------------------
# 3. Staff & OR-Tools Optimization Tests (including prior_week_hours & rest)
# ---------------------------------------------------------------------------

def test_staff_qualification_and_ortools_constraints():
    today = date(2026, 12, 15)
    iso = today.isocalendar()
    wk_key = f"{iso.year}-W{iso.week:02d}"

    staff = [
        {
            "id": 1, "staff_code": "S1", "full_name": "Nurse One", "department_code": "EMERG",
            "role": "Emergency Nurse", "qualification": "RN-Emergency", "preferred_shift": "Night",
            "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": True,
            "leave_status": "Active", "cross_trained_departments": "", "hourly_cost_index": 1.0,
            "prior_week_hours": {wk_key: 0},
        },
        {
            "id": 2, "staff_code": "S2", "full_name": "Nurse Two", "department_code": "EMERG",
            "role": "Emergency Nurse", "qualification": "RN-Emergency", "preferred_shift": "Morning",
            "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": True,
            "leave_status": "Active", "cross_trained_departments": "", "hourly_cost_index": 1.0,
            "prior_week_hours": {wk_key: 0},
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
    assert not ((1, 10) in assigned_pairs and (1, 11) in assigned_pairs)

    # Prior weekly hours cap: if S2 already worked 36h in wk_key, S2 cannot take an 8h shift (36+8 > 40)
    capped_s2 = {**staff[1], "prior_week_hours": {wk_key: 36}}
    capped_res = optimize_staff_allocation([staff[0], capped_s2], shifts, existing_assignments=[], allow_slack=False)
    assert capped_res["feasible"] is False

    # Infeasible when S2 is removed (1 nurse cannot work Night D and Morning D+1 under strict mode)
    infeasible_res = optimize_staff_allocation([staff[0], staff[2], staff[3]], shifts, existing_assignments=[], allow_slack=False)
    assert infeasible_res["feasible"] is False
    assert infeasible_res["status"] == "Infeasible"
    assert len(infeasible_res["constraint_violations"]) > 0


# ---------------------------------------------------------------------------
# 4. Crisis Simulation Standalone Edge-Case Test
# ---------------------------------------------------------------------------

def test_crisis_simulation_extreme_bounds_and_reset():
    today = date(2026, 12, 15)
    baseline = {
        "departments": [
            {
                "code": "EMERG", "name": "Emergency", "occupied_beds": 30,
                "operational_capacity": 35, "forecast_24h_admissions": 20.0,
                "expected_discharges": 18.0, "warning_occupancy_pct": 85.0, "critical_occupancy_pct": 95.0,
            }
        ],
        "inventory": [
            {
                "id": 1, "item_code": "I1", "name": "Mask", "category": "PPE", "unit": "boxes",
                "current_stock": 200.0, "avg_daily_usage": 40.0, "min_stock_threshold": 100.0,
                "safety_stock": 80.0, "target_stock": 400.0, "supplier_lead_time_days": 4,
                "usage_history": [40.0] * 14,
            }
        ],
        "baseline_demand_multiplier": 1.0,
        "staff": [
            {
                "id": 1, "staff_code": "S1", "full_name": "Nurse A", "department_code": "EMERG",
                "role": "Emergency Nurse", "qualification": "RN-Emergency", "preferred_shift": "Morning",
                "max_weekly_hours": 40, "assigned_hours_week": 0, "is_available": True,
                "leave_status": "Active", "cross_trained_departments": "", "hourly_cost_index": 1.0,
            }
        ],
        "shifts": [
            {
                "id": 1, "shift_date": today, "department_code": "EMERG", "shift_type": "Morning",
                "duration_hours": 8, "required_staff": 1, "required_qualification": "RN-Emergency",
            }
        ],
        "assignments": [{"staff_id": 1, "shift_id": 1}],
        "baseline_optimization": {"unfilled_after": 0},
    }

    # Reset (0% change) yields 0 deltas
    zero_sim = run_crisis_simulation(baseline, {
        "admission_increase_pct": 0, "emergency_surge_pct": 0,
        "bed_capacity_reduction_pct": 0, "staff_unavailable_pct": 0, "supplier_delay_days": 0,
    })
    assert zero_sim["comparison"]["deltas"]["admission_delta"] == 0.0
    assert zero_sim["comparison"]["deltas"]["staffing_gap_delta"] == 0

    # Extreme 100% staff reduction should not crash
    extreme_sim = run_crisis_simulation(baseline, {
        "admission_increase_pct": 80, "emergency_surge_pct": 100,
        "bed_capacity_reduction_pct": 50, "staff_unavailable_pct": 100, "supplier_delay_days": 14,
    })
    assert extreme_sim["comparison"]["crisis"]["available_staff"] == 0
    assert extreme_sim["comparison"]["crisis"]["capacity_gap"] > 0


# ---------------------------------------------------------------------------
# 5. End-to-End Backend API, Auth & Integration Tests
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


def test_api_integration_dashboard_beds_optimization_simulation_auth_and_decisions(api_db_override):
    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            # Health
            h = await client.get("/api/health")
            assert h.status_code == 200
            assert h.json()["beds_seeded"] == 200

            # Auth login (invalid -> 401, valid -> JWT + /auth/me)
            bad_login = await client.post("/api/auth/login", json={"email": "admin@bloomhealth.demo", "password": "wrong"})
            assert bad_login.status_code == 401
            good_login = await client.post("/api/auth/login", json={"email": "admin@bloomhealth.demo", "password": "bloomhealth-demo"})
            assert good_login.status_code == 200
            token = good_login.json()["access_token"]
            me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert me.status_code == 200
            assert me.json()["authenticated"] is True

            # Read-only demo header must be rejected on admin mutations
            forbidden = await client.patch(
                "/api/alerts/1/status",
                json={"status": "Reviewed"},
                headers={"X-Demo-Role": "Viewer"},
            )
            assert forbidden.status_code == 403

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

            # Bed status mutation & expected_turnover_hours reset check
            beds = (await client.get("/api/beds")).json()["beds"]
            target_bed = next(b for b in beds if b["status"] == "Available")
            patch_clean = await client.patch(
                f"/api/beds/{target_bed['id']}/status",
                json={"status": "Cleaning", "notes": "Test turnover"},
            )
            assert patch_clean.status_code == 200
            assert patch_clean.json()["expected_turnover_hours"] == 1.5
            patch_avail = await client.patch(
                f"/api/beds/{target_bed['id']}/status",
                json={"status": "Available", "notes": ""},
            )
            assert patch_avail.status_code == 200
            assert patch_avail.json()["expected_turnover_hours"] == 0.0

            # OR-Tools Optimization endpoint (both preview and apply_proposed=True)
            opt_res = await client.post(
                "/api/optimization/run",
                json={"scenario_label": "Pytest Opt", "horizon_days": 3, "allow_slack": True, "apply_proposed": True},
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

            # CSV Export for all supported types
            for rtype in ("summary", "admissions", "beds", "inventory"):
                csv_res = await client.get(f"/api/reports/export?report_type={rtype}&days=14")
                assert csv_res.status_code == 200
                assert len(csv_res.text) > 20

    asyncio.run(_run())
