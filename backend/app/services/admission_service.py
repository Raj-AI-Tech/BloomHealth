"""Admission history, ML forecasting, and evaluation service."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import TRAINED_MODELS_DIR, get_settings
from app.models import Admission, Department, ForecastRecord
from intelligence.evaluation.evaluator import load_evaluation_summary
from intelligence.forecasting.admission_forecaster import (
    AdmissionForecasterService,
    train_and_evaluate_forecaster,
)


def get_admissions_dataframe(db: Session) -> pd.DataFrame:
    """Load full historical admissions joined with department codes into a DataFrame."""
    rows = db.execute(
        select(
            Admission.admission_date,
            Department.code.label("department_code"),
            Admission.admission_count,
            Admission.emergency_count,
            Admission.scheduled_count,
            Admission.discharge_count,
            Admission.surge_flag,
        )
        .join(Department, Admission.department_id == Department.id)
        .order_by(Admission.admission_date.asc(), Department.code.asc())
    ).all()

    return pd.DataFrame(
        [
            {
                "admission_date": r.admission_date,
                "department_code": r.department_code,
                "admission_count": r.admission_count,
                "emergency_count": r.emergency_count,
                "scheduled_count": r.scheduled_count,
                "discharge_count": r.discharge_count,
                "surge_flag": r.surge_flag,
            }
            for r in rows
        ]
    )


def get_admission_history(
    db: Session,
    department_code: Optional[str] = None,
    days: int = 60,
) -> Dict[str, Any]:
    """Return daily historical admissions (hospital-wide and per-department)."""
    max_date = db.scalar(select(func.max(Admission.admission_date))) or date.today()
    start_date = max_date - timedelta(days=max(1, days - 1))

    stmt = (
        select(
            Admission.admission_date,
            Department.code.label("department_code"),
            Department.name.label("department_name"),
            Admission.admission_count,
            Admission.emergency_count,
            Admission.scheduled_count,
            Admission.discharge_count,
            Admission.surge_flag,
        )
        .join(Department, Admission.department_id == Department.id)
        .where(Admission.admission_date >= start_date)
        .order_by(Admission.admission_date.asc(), Department.code.asc())
    )
    if department_code and department_code != "ALL":
        stmt = stmt.where(Department.code == department_code)

    rows = db.execute(stmt).all()
    records = [
        {
            "date": r.admission_date.isoformat(),
            "department_code": r.department_code,
            "department_name": r.department_name,
            "admission_count": r.admission_count,
            "emergency_count": r.emergency_count,
            "scheduled_count": r.scheduled_count,
            "discharge_count": r.discharge_count,
            "surge_flag": r.surge_flag,
        }
        for r in rows
    ]

    # Daily aggregate series
    daily_map: Dict[str, Dict[str, Any]] = {}
    for rec in records:
        d = rec["date"]
        if d not in daily_map:
            daily_map[d] = {
                "date": d,
                "admissions": 0,
                "emergency": 0,
                "scheduled": 0,
                "discharges": 0,
                "surge": False,
            }
        daily_map[d]["admissions"] += rec["admission_count"]
        daily_map[d]["emergency"] += rec["emergency_count"]
        daily_map[d]["scheduled"] += rec["scheduled_count"]
        daily_map[d]["discharges"] += rec["discharge_count"]
        daily_map[d]["surge"] = daily_map[d]["surge"] or rec["surge_flag"]

    return {
        "is_synthetic": True,
        "days": days,
        "department_filter": department_code or "ALL",
        "daily_totals": list(daily_map.values()),
        "records": records,
    }


def get_admission_forecasts(
    db: Session,
    department_code: Optional[str] = None,
    horizon_hours: Optional[int] = None,
) -> Dict[str, Any]:
    """Return persisted ML admission forecasts, aggregated totals, and model evaluation."""
    stmt = (
        select(
            ForecastRecord,
            Department.code.label("department_code"),
            Department.name.label("department_name"),
        )
        .join(Department, ForecastRecord.department_id == Department.id)
        .order_by(ForecastRecord.horizon_hours.asc(), Department.code.asc())
    )
    if department_code and department_code != "ALL":
        stmt = stmt.where(Department.code == department_code)
    if horizon_hours is not None:
        stmt = stmt.where(ForecastRecord.horizon_hours <= horizon_hours)

    rows = db.execute(stmt).all()
    items = []
    by_horizon: Dict[int, Dict[str, Any]] = {}

    for fc, d_code, d_name in rows:
        item = {
            "id": fc.id,
            "forecast_date": fc.forecast_date.isoformat(),
            "horizon_hours": fc.horizon_hours,
            "department_code": d_code,
            "department_name": d_name,
            "predicted_admissions": fc.predicted_admissions,
            "lower_bound": fc.lower_bound,
            "upper_bound": fc.upper_bound,
            "baseline_prediction": fc.baseline_prediction,
            "historical_avg": fc.historical_avg,
            "model_name": fc.model_name,
            "model_version": fc.model_version,
            "generated_at": fc.generated_at.isoformat(),
        }
        items.append(item)

        h = fc.horizon_hours
        if h not in by_horizon:
            by_horizon[h] = {
                "horizon_hours": h,
                "forecast_date": fc.forecast_date.isoformat(),
                "predicted_admissions": 0.0,
                "lower_bound": 0.0,
                "upper_bound": 0.0,
                "baseline_prediction": 0.0,
            }
        by_horizon[h]["predicted_admissions"] = round(by_horizon[h]["predicted_admissions"] + fc.predicted_admissions, 1)
        by_horizon[h]["lower_bound"] = round(by_horizon[h]["lower_bound"] + fc.lower_bound, 1)
        by_horizon[h]["upper_bound"] = round(by_horizon[h]["upper_bound"] + fc.upper_bound, 1)
        by_horizon[h]["baseline_prediction"] = round(by_horizon[h]["baseline_prediction"] + fc.baseline_prediction, 1)

    evaluation = load_evaluation_summary(TRAINED_MODELS_DIR)

    return {
        "is_synthetic": True,
        "forecast_note": "Predicted values generated by Scikit-learn model trained on synthetic history; uncertainty bands represent 80% empirical holdout residual intervals.",
        "horizon_summary": [by_horizon[k] for k in sorted(by_horizon.keys())],
        "forecasts": items,
        "evaluation": evaluation,
    }


def refresh_forecasts(db: Session, retrain: bool = False) -> Dict[str, Any]:
    """Re-run ML forecasting (and optionally retrain) from current DB admission history."""
    settings = get_settings()
    adm_df = get_admissions_dataframe(db)
    if adm_df.empty:
        return {"status": "empty"}

    if retrain or not (TRAINED_MODELS_DIR / "admission_forecaster.joblib").exists():
        train_and_evaluate_forecaster(
            adm_df,
            model_dir=TRAINED_MODELS_DIR,
            random_seed=settings.random_seed,
        )

    forecaster = AdmissionForecasterService(TRAINED_MODELS_DIR)
    forecaster.load()
    preds = forecaster.predict_horizon(adm_df, horizon_days=3)

    dept_map = {d.code: d.id for d in db.scalars(select(Department)).all()}
    db.execute(delete(ForecastRecord))
    for fc in preds:
        db.add(
            ForecastRecord(
                forecast_date=fc["forecast_date"],
                department_id=dept_map[fc["department_code"]],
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
    return get_admission_forecasts(db)
