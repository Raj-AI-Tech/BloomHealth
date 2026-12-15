"""Time-series feature engineering for hospital admission forecasting."""

from __future__ import annotations

import math
from typing import List

import numpy as np
import pandas as pd


FEATURE_COLUMNS: List[str] = [
    "dept_idx",
    "day_of_week",
    "is_weekend",
    "month",
    "dow_sin",
    "dow_cos",
    "doy_sin",
    "doy_cos",
    "lag_1",
    "lag_2",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_std_7",
    "trend_7_14",
    "emergency_ratio_7",
]

DEPT_CODE_TO_IDX = {
    "GEN_MED": 0,
    "EMERG": 1,
    "SURG": 2,
    "PEDS": 3,
    "ORTHO": 4,
}


def build_admission_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create strictly causal (past-only) time-series features per department.

    Expected input columns:
      - admission_date (date/datetime)
      - department_code (str)
      - admission_count (numeric)
      - emergency_count (numeric, optional)
    """
    data = df.copy()
    data["admission_date"] = pd.to_datetime(data["admission_date"])
    data = data.sort_values(["department_code", "admission_date"]).reset_index(drop=True)

    if "emergency_count" not in data.columns:
        data["emergency_count"] = data["admission_count"] * 0.4

    frames = []
    for dept_code, grp in data.groupby("department_code", sort=False):
        g = grp.copy()
        s = g["admission_count"].astype(float)
        em = g["emergency_count"].astype(float)

        g["dept_idx"] = DEPT_CODE_TO_IDX.get(str(dept_code), 0)
        dow = g["admission_date"].dt.weekday
        doy = g["admission_date"].dt.dayofyear
        g["day_of_week"] = dow
        g["is_weekend"] = (dow >= 5).astype(int)
        g["month"] = g["admission_date"].dt.month
        g["dow_sin"] = np.sin(2 * math.pi * dow / 7.0)
        g["dow_cos"] = np.cos(2 * math.pi * dow / 7.0)
        g["doy_sin"] = np.sin(2 * math.pi * doy / 365.25)
        g["doy_cos"] = np.cos(2 * math.pi * doy / 365.25)

        # Strictly lagged features (shifted by >= 1 day to avoid data leakage)
        shifted_1 = s.shift(1)
        g["lag_1"] = shifted_1
        g["lag_2"] = s.shift(2)
        g["lag_7"] = s.shift(7)
        g["lag_14"] = s.shift(14)
        g["rolling_mean_7"] = shifted_1.rolling(window=7, min_periods=3).mean()
        g["rolling_mean_14"] = shifted_1.rolling(window=14, min_periods=5).mean()
        g["rolling_std_7"] = shifted_1.rolling(window=7, min_periods=3).std().fillna(0.0)
        g["trend_7_14"] = g["rolling_mean_7"] - g["rolling_mean_14"]
        em_ratio_series = (em / s.clip(lower=1.0)).shift(1)
        g["emergency_ratio_7"] = em_ratio_series.rolling(window=7, min_periods=2).mean().fillna(0.4)

        # Seasonal naive baseline: same weekday 7 days prior (fallback to rolling_mean_7)
        g["baseline_pred"] = g["lag_7"].fillna(g["rolling_mean_7"])
        frames.append(g)

    featured = pd.concat(frames, ignore_index=True)
    featured = featured.sort_values(["admission_date", "department_code"]).reset_index(drop=True)
    return featured
