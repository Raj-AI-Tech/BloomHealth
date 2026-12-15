"""Scikit-learn admission forecasting pipeline with chronological evaluation & persistence."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

from intelligence.preprocessing.features import FEATURE_COLUMNS, build_admission_features


MODEL_VERSION = "v1.0.0"


def evaluate_predictions(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    """Compute honest regression metrics on holdout predictions."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    mape = float(np.mean(np.abs(y_true - y_pred) / np.maximum(1.0, y_true)) * 100.0)
    return {
        "mae": round(mae, 3),
        "rmse": round(rmse, 3),
        "mape_pct": round(mape, 2),
    }


def train_and_evaluate_forecaster(
    admissions_df: pd.DataFrame,
    model_dir: Path,
    holdout_days: int = 45,
    random_seed: int = 42,
) -> Dict[str, Any]:
    """
    Train candidate ML regressors on chronological split (no random shuffling),
    compare against seasonal naive baseline, persist the best model & evaluation report.
    """
    featured = build_admission_features(admissions_df)
    clean = featured.dropna(subset=FEATURE_COLUMNS + ["admission_count", "baseline_pred"]).copy()

    unique_dates = sorted(clean["admission_date"].unique())
    if len(unique_dates) <= holdout_days + 30:
        holdout_days = max(14, len(unique_dates) // 5)

    split_date = unique_dates[-holdout_days]
    train_df = clean[clean["admission_date"] < split_date].copy()
    test_df = clean[clean["admission_date"] >= split_date].copy()

    X_train = train_df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_train = train_df["admission_count"].to_numpy(dtype=float)
    X_test = test_df[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_test = test_df["admission_count"].to_numpy(dtype=float)

    baseline_pred = np.maximum(0.0, test_df["baseline_pred"].to_numpy(dtype=float))
    baseline_metrics = evaluate_predictions(y_test, baseline_pred)

    candidates = {
        "GradientBoostingRegressor": GradientBoostingRegressor(
            n_estimators=220,
            learning_rate=0.045,
            max_depth=3,
            subsample=0.85,
            random_state=random_seed,
        ),
        "RandomForestRegressor": RandomForestRegressor(
            n_estimators=220,
            max_depth=10,
            min_samples_leaf=4,
            random_state=random_seed,
            n_jobs=1,
        ),
    }

    candidate_results: Dict[str, Any] = {}
    best_name = ""
    best_model = None
    best_mae = float("inf")
    best_test_preds = None

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = np.maximum(0.0, model.predict(X_test))
        metrics = evaluate_predictions(y_test, preds)
        candidate_results[name] = metrics
        if metrics["mae"] < best_mae:
            best_mae = metrics["mae"]
            best_name = name
            best_model = model
            best_test_preds = preds

    assert best_model is not None and best_test_preds is not None

    # Empirical residual quantiles per department for honest prediction intervals (80% interval)
    test_df = test_df.copy()
    test_df["ml_pred"] = best_test_preds
    test_df["residual"] = test_df["admission_count"] - test_df["ml_pred"]

    dept_residual_q: Dict[str, Dict[str, float]] = {}
    for dept_code, grp in test_df.groupby("department_code"):
        res = grp["residual"].to_numpy(dtype=float)
        # Ensure sensible symmetric/empirical spread
        q10 = float(np.quantile(res, 0.10))
        q90 = float(np.quantile(res, 0.90))
        dept_residual_q[str(dept_code)] = {
            "q10": round(q10, 3),
            "q90": round(q90, 3),
            "std": round(float(np.std(res)), 3),
        }

    # Per-department evaluation breakdown
    dept_eval: List[Dict[str, Any]] = []
    for dept_code, grp in test_df.groupby("department_code"):
        m_ml = evaluate_predictions(grp["admission_count"].to_numpy(), grp["ml_pred"].to_numpy())
        m_base = evaluate_predictions(grp["admission_count"].to_numpy(), grp["baseline_pred"].to_numpy())
        dept_eval.append(
            {
                "department_code": str(dept_code),
                "ml_mae": m_ml["mae"],
                "baseline_mae": m_base["mae"],
                "ml_rmse": m_ml["rmse"],
                "beats_baseline": m_ml["mae"] <= m_base["mae"],
            }
        )

    # Holdout sample series (last 21 days aggregated hospital-wide for chart comparison)
    daily_cmp = (
        test_df.groupby("admission_date", as_index=False)[["admission_count", "ml_pred", "baseline_pred"]]
        .sum()
        .sort_values("admission_date")
        .tail(21)
    )
    holdout_comparison = [
        {
            "date": row["admission_date"].strftime("%Y-%m-%d"),
            "actual": round(float(row["admission_count"]), 1),
            "predicted": round(float(row["ml_pred"]), 1),
            "baseline": round(float(row["baseline_pred"]), 1),
        }
        for _, row in daily_cmp.iterrows()
    ]

    # Refit winning architecture on full dataset for production forecasting, preserving holdout error stats
    X_full = clean[FEATURE_COLUMNS].to_numpy(dtype=float)
    y_full = clean["admission_count"].to_numpy(dtype=float)
    final_model = candidates[best_name]
    final_model.fit(X_full, y_full)

    mae_improvement_pct = round(
        ((baseline_metrics["mae"] - candidate_results[best_name]["mae"]) / max(0.01, baseline_metrics["mae"])) * 100.0,
        2,
    )

    evaluation_report = {
        "model_name": best_name,
        "model_version": MODEL_VERSION,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "split_strategy": "Chronological time-ordered holdout (no shuffling)",
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "holdout_days": int(holdout_days),
        "split_date": pd.Timestamp(split_date).strftime("%Y-%m-%d"),
        "baseline_name": "Seasonal Naive (Same Weekday Prior Week)",
        "baseline_metrics": baseline_metrics,
        "selected_model_metrics": candidate_results[best_name],
        "candidate_models": candidate_results,
        "beats_baseline": candidate_results[best_name]["mae"] < baseline_metrics["mae"],
        "mae_improvement_vs_baseline_pct": mae_improvement_pct,
        "department_evaluation": dept_eval,
        "residual_quantiles": dept_residual_q,
        "holdout_comparison": holdout_comparison,
        "feature_importances": {
            feat: round(float(imp), 4)
            for feat, imp in zip(FEATURE_COLUMNS, getattr(final_model, "feature_importances_", [0.0] * len(FEATURE_COLUMNS)))
        },
    }

    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": final_model,
            "model_name": best_name,
            "model_version": MODEL_VERSION,
            "feature_columns": FEATURE_COLUMNS,
            "residual_quantiles": dept_residual_q,
        },
        model_dir / "admission_forecaster.joblib",
    )
    (model_dir / "evaluation_report.json").write_text(
        json.dumps(evaluation_report, indent=2), encoding="utf-8"
    )
    return evaluation_report


class AdmissionForecasterService:
    """Reusable recursive multi-step admission forecaster using saved Scikit-learn artifact."""

    def __init__(self, model_dir: Path):
        self.model_dir = model_dir
        self.artifact_path = model_dir / "admission_forecaster.joblib"
        self.report_path = model_dir / "evaluation_report.json"
        self._bundle: Optional[Dict[str, Any]] = None
        self._report: Optional[Dict[str, Any]] = None

    def is_trained(self) -> bool:
        return self.artifact_path.exists()

    def load(self) -> None:
        if not self.artifact_path.exists():
            raise FileNotFoundError(f"Trained model artifact not found at {self.artifact_path}")
        self._bundle = joblib.load(self.artifact_path)
        if self.report_path.exists():
            self._report = json.loads(self.report_path.read_text(encoding="utf-8"))

    def get_evaluation_report(self) -> Dict[str, Any]:
        if self._report is None:
            self.load()
        return self._report or {}

    def predict_horizon(
        self,
        history_df: pd.DataFrame,
        horizon_days: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Recursively predict daily department admissions for 1..horizon_days (24h, 48h, 72h).
        """
        if self._bundle is None:
            self.load()
        assert self._bundle is not None

        model = self._bundle["model"]
        model_name = self._bundle["model_name"]
        model_version = self._bundle["model_version"]
        residual_quantiles = self._bundle.get("residual_quantiles", {})

        df = history_df.copy()
        df["admission_date"] = pd.to_datetime(df["admission_date"])
        last_date = df["admission_date"].max().date()
        departments = sorted(df["department_code"].unique())

        generated_at = datetime.now(timezone.utc)
        forecasts: List[Dict[str, Any]] = []

        working_df = df[["admission_date", "department_code", "admission_count", "emergency_count"]].copy()

        for step in range(1, horizon_days + 1):
            target_date = last_date + timedelta(days=step)
            horizon_hours = step * 24

            # Append placeholder rows for target_date so causal feature builder computes lags cleanly
            placeholders = pd.DataFrame(
                [
                    {
                        "admission_date": pd.Timestamp(target_date),
                        "department_code": d_code,
                        "admission_count": np.nan,
                        "emergency_count": np.nan,
                    }
                    for d_code in departments
                ]
            )
            augmented = pd.concat([working_df, placeholders], ignore_index=True)
            featured = build_admission_features(augmented)
            day_rows = featured[featured["admission_date"] == pd.Timestamp(target_date)].copy()

            new_history_rows: List[Dict[str, Any]] = []
            for _, row in day_rows.iterrows():
                d_code = str(row["department_code"])
                X_row = row[FEATURE_COLUMNS].to_numpy(dtype=float).reshape(1, -1)
                pred_val = float(max(0.0, model.predict(X_row)[0]))
                baseline_val = float(max(0.0, row["baseline_pred"])) if pd.notna(row["baseline_pred"]) else pred_val
                hist_avg = float(row["rolling_mean_14"]) if pd.notna(row["rolling_mean_14"]) else pred_val

                q_info = residual_quantiles.get(d_code, {"q10": -2.5, "q90": 2.5, "std": 2.0})
                # Uncertainty widens modestly with horizon step (sqrt(step))
                horizon_scale = float(np.sqrt(step))
                lower = max(0.0, pred_val + q_info["q10"] * horizon_scale)
                upper = max(lower, pred_val + q_info["q90"] * horizon_scale)

                forecasts.append(
                    {
                        "forecast_date": target_date,
                        "department_code": d_code,
                        "horizon_hours": horizon_hours,
                        "predicted_admissions": round(pred_val, 1),
                        "lower_bound": round(lower, 1),
                        "upper_bound": round(upper, 1),
                        "baseline_prediction": round(baseline_val, 1),
                        "historical_avg": round(hist_avg, 1),
                        "model_name": model_name,
                        "model_version": model_version,
                        "generated_at": generated_at,
                    }
                )

                em_ratio = float(row["emergency_ratio_7"]) if pd.notna(row["emergency_ratio_7"]) else 0.4
                new_history_rows.append(
                    {
                        "admission_date": pd.Timestamp(target_date),
                        "department_code": d_code,
                        "admission_count": pred_val,
                        "emergency_count": pred_val * em_ratio,
                    }
                )

            working_df = pd.concat([working_df, pd.DataFrame(new_history_rows)], ignore_index=True)

        return forecasts
