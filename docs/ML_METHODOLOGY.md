# BloomHealth ML & Optimization Methodology

## 1. Admission Forecasting (`intelligence/forecasting/admission_forecaster.py`)

### Feature Engineering (Strictly Causal)
For each department, `build_admission_features` generates past-only features shifted by at least 1 day to eliminate data leakage:
- Calendar signals: `day_of_week`, `is_weekend`, `month`, cyclical encodings (`dow_sin`, `dow_cos`, `doy_sin`, `doy_cos`)
- Lagged admissions: `lag_1`, `lag_2`, `lag_7`, `lag_14`
- Rolling statistics: `rolling_mean_7`, `rolling_mean_14`, `rolling_std_7`, `trend_7_14`
- Emergency share: `emergency_ratio_7`

### Chronological Evaluation (No Shuffling)
- The last 45 days of the 365-day synthetic history serve as a strict out-of-time holdout set.
- Both `GradientBoostingRegressor` and `RandomForestRegressor` are evaluated against a **Seasonal Naive Baseline** (same weekday 7 days prior) using **MAE**, **RMSE**, and **MAPE**.
- The model with lower holdout MAE is selected, and 80% empirical prediction intervals (`q10` / `q90` residuals per department scaled by `sqrt(horizon_step)`) are persisted for honest uncertainty reporting.
- Recursive multi-step forecasting produces 24h, 48h, and 72h predictions.

## 2. Bed Capacity & Inventory Forecasting
- **Bed Occupancy Projection:**
  `Projected Occupancy = Current Occupied + Expected Admissions (ML) − Expected Discharges`
- **Inventory Depletion (`intelligence/inventory_prediction/inventory_forecaster.py`):**
  Blends Simple Exponential Smoothing (`alpha=0.32`) and 7-day rolling usage, scaled by the 24h ML admission demand multiplier:
  - `Days Remaining = Current Stock / Predicted Daily Usage`
  - `Reorder Point = (Predicted Daily Usage × Supplier Lead Time) + Safety Stock`
  - `Suggested Reorder Quantity = max(0, Target Stock − Current Stock)`

## 3. Constrained Resource Optimization (`intelligence/optimization/resource_optimizer.py`)
Solved with **Google OR-Tools CP-SAT** over binary decision variables `x[staff, shift] ∈ {0, 1}`:
- **Hard Constraints (never relaxed):**
  1. Active availability & approved leave respected
  2. Strict qualification & department / cross-training eligibility
  3. Maximum 1 shift per staff member per calendar day
  4. Rest enforcement: Night shift on day `D` prohibits Morning shift on day `D+1`
  5. Weekly working-hour cap (`max_weekly_hours`)
- **Objective:** Minimize unfilled shift deficit (`10,000 × slack`), disruption to confirmed assignments, shift-preference mismatches, and hourly cost index.
- In strict mode (`allow_slack=False`), infeasible scenarios return `Infeasible` with exact blocking constraint diagnostics rather than fabricating assignments.
