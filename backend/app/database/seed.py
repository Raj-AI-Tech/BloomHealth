"""Idempotent database initialization and synthetic dataset seeding."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

# Ensure root directory is importable for intelligence package
ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import DATA_DIR, TRAINED_MODELS_DIR, get_settings
from app.core.logging import logger
from app.core.security import get_password_hash
from app.database.base import Base
from app.database.connection import engine
from app.models import (
    Admission,
    Bed,
    Department,
    ForecastRecord,
    InventoryItem,
    InventoryUsage,
    Shift,
    Staff,
    StaffAssignment,
    SystemSetting,
    User,
)
from intelligence.data_generation.generator import (
    export_synthetic_csvs,
    generate_synthetic_hospital_data,
)
from intelligence.forecasting.admission_forecaster import (
    AdmissionForecasterService,
    train_and_evaluate_forecaster,
)


DEFAULT_SETTINGS = [
    ("hospital_name", "BloomHealth General (Synthetic)", "Hospital identifier shown in the command portal."),
    ("bed_warning_threshold", "85", "Projected bed occupancy % triggering Warning alert."),
    ("bed_critical_threshold", "95", "Projected bed occupancy % triggering Critical alert."),
    ("inventory_safety_days", "2.5", "Target safety stock buffer in days of expected usage."),
    ("max_weekly_staff_hours", "40", "Default maximum weekly working hours constraint."),
    ("synthetic_data_notice", "All metrics, forecasts, and records are synthetic demonstration data.", "Transparency banner text."),
]


def create_tables() -> None:
    """Create all SQLAlchemy database tables if they do not exist."""
    Base.metadata.create_all(bind=engine)


def seed_database(db: Session, force_retrain: bool = False) -> Dict[str, int]:
    """
    Idempotently seed synthetic hospital data, train ML model if missing,
    and generate initial forecasts. Safe to call repeatedly without duplicating records.
    """
    settings = get_settings()
    create_tables()

    # 1. Demo Users
    existing_admin = db.scalar(select(User).where(User.email == settings.demo_admin_email))
    if not existing_admin:
        db.add(
            User(
                email=settings.demo_admin_email,
                full_name="Dr. Elena Vance (Demo Admin)",
                role="Hospital Administrator",
                hashed_password=get_password_hash(settings.demo_admin_password),
                is_active=True,
            )
        )
        db.add(
            User(
                email="ops@bloomhealth.demo",
                full_name="Marcus Chen (Ops Coordinator)",
                role="Operations Manager",
                hashed_password=get_password_hash("bloomhealth-ops"),
                is_active=True,
            )
        )
        db.flush()

    # 2. System Settings
    for key, val, desc in DEFAULT_SETTINGS:
        if not db.scalar(select(SystemSetting).where(SystemSetting.key == key)):
            db.add(SystemSetting(key=key, value=val, description=desc))
    db.flush()

    # Check if core operational data already exists
    dept_count = db.scalar(select(func.count(Department.id))) or 0
    if dept_count > 0:
        db.commit()
        from app.services.intelligence_sync import sync_operational_intelligence

        sync_operational_intelligence(db)
        return {
            "departments": dept_count,
            "beds": db.scalar(select(func.count(Bed.id))) or 0,
            "admissions": db.scalar(select(func.count(Admission.id))) or 0,
            "staff": db.scalar(select(func.count(Staff.id))) or 0,
            "inventory_items": db.scalar(select(func.count(InventoryItem.id))) or 0,
        }

    logger.info("Generating synthetic hospital dataset (seed=%s)...", settings.random_seed)
    dataset = generate_synthetic_hospital_data(seed=settings.random_seed)
    export_synthetic_csvs(dataset, DATA_DIR / "synthetic")

    # 3. Departments
    dept_map: Dict[str, Department] = {}
    for d in dataset.departments:
        dept_obj = Department(**d)
        db.add(dept_obj)
        dept_map[d["code"]] = dept_obj
    db.flush()

    # 4. Beds
    for b in dataset.beds:
        db.add(
            Bed(
                bed_code=b["bed_code"],
                department_id=dept_map[b["department_code"]].id,
                ward=b["ward"],
                bed_category=b["bed_category"],
                status=b["status"],
                notes=b["notes"],
                expected_turnover_hours=b["expected_turnover_hours"],
                last_updated=b["last_updated"],
            )
        )

    # 5. Admissions (365 days x 5 departments)
    for _, row in dataset.admissions.iterrows():
        db.add(
            Admission(
                admission_date=row["admission_date"].date() if hasattr(row["admission_date"], "date") else row["admission_date"],
                department_id=dept_map[row["department_code"]].id,
                admission_count=int(row["admission_count"]),
                emergency_count=int(row["emergency_count"]),
                scheduled_count=int(row["scheduled_count"]),
                discharge_count=int(row["discharge_count"]),
                surge_flag=bool(row["surge_flag"]),
            )
        )

    # 6. Staff (120)
    staff_map: Dict[str, Staff] = {}
    for s in dataset.staff:
        st_obj = Staff(
            staff_code=s["staff_code"],
            full_name=s["full_name"],
            department_id=dept_map[s["department_code"]].id,
            role=s["role"],
            qualification=s["qualification"],
            preferred_shift=s["preferred_shift"],
            max_weekly_hours=s["max_weekly_hours"],
            assigned_hours_week=s["assigned_hours_week"],
            is_available=s["is_available"],
            leave_status=s["leave_status"],
            cross_trained_departments=s["cross_trained_departments"],
            hourly_cost_index=s["hourly_cost_index"],
        )
        db.add(st_obj)
        staff_map[s["staff_code"]] = st_obj
    db.flush()

    # 7. Shifts (30 days x 5 depts x 3 shifts)
    shift_map: Dict[tuple, Shift] = {}
    for sh in dataset.shifts:
        sh_obj = Shift(
            shift_date=sh["shift_date"],
            department_id=dept_map[sh["department_code"]].id,
            shift_type=sh["shift_type"],
            duration_hours=sh["duration_hours"],
            required_staff=sh["required_staff"],
            required_qualification=sh["required_qualification"],
        )
        db.add(sh_obj)
        shift_map[(sh["shift_date"], sh["department_code"], sh["shift_type"])] = sh_obj
    db.flush()

    # 8. Staff Assignments
    for a in dataset.assignments:
        sh_obj = shift_map[(a["shift_date"], a["department_code"], a["shift_type"])]
        st_obj = staff_map[a["staff_code"]]
        db.add(
            StaffAssignment(
                staff_id=st_obj.id,
                shift_id=sh_obj.id,
                assignment_status=a["assignment_status"],
                is_proposed=a["is_proposed"],
            )
        )

    # 9. Inventory Items & 180-day Usage History
    item_map: Dict[str, InventoryItem] = {}
    for item in dataset.inventory_items:
        inv_obj = InventoryItem(**item)
        db.add(inv_obj)
        item_map[item["item_code"]] = inv_obj
    db.flush()

    for _, row in dataset.inventory_usage.iterrows():
        db.add(
            InventoryUsage(
                item_id=item_map[row["item_code"]].id,
                usage_date=row["usage_date"].date() if hasattr(row["usage_date"], "date") else row["usage_date"],
                quantity_used=float(row["quantity_used"]),
                restock_received=float(row["restock_received"]),
            )
        )

    db.commit()

    # 10. Train ML Model & Persist 24h / 48h / 72h Forecasts
    forecaster = AdmissionForecasterService(TRAINED_MODELS_DIR)
    if force_retrain or not forecaster.is_trained():
        logger.info("Training Scikit-learn admission forecasting pipeline...")
        train_and_evaluate_forecaster(
            dataset.admissions,
            model_dir=TRAINED_MODELS_DIR,
            random_seed=settings.random_seed,
        )
        forecaster.load()

    forecast_rows = forecaster.predict_horizon(dataset.admissions, horizon_days=3)
    for fc in forecast_rows:
        db.add(
            ForecastRecord(
                forecast_date=fc["forecast_date"],
                department_id=dept_map[fc["department_code"]].id,
                horizon_hours=fc["horizon_hours"],
                predicted_admissions=fc["predicted_admissions"],
                lower_bound=fc["lower_bound"],
                upper_bound=fc["upper_bound"],
                baseline_prediction=fc["baseline_prediction"],
                historical_avg=fc["historical_avg"],
                model_name=fc["model_name"],
                model_version=fc["model_version"],
                generated_at=fc["generated_at"],
            )
        )
    db.commit()

    # 11. Sync Alerts, Recommendations & Run initial Optimization snapshot
    from app.services.intelligence_sync import sync_operational_intelligence

    sync_operational_intelligence(db)

    return {
        "departments": len(dataset.departments),
        "beds": len(dataset.beds),
        "admissions": len(dataset.admissions),
        "staff": len(dataset.staff),
        "inventory_items": len(dataset.inventory_items),
    }
