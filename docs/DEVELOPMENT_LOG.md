# BloomHealth Development Log

## Phase 1 — Foundation
- Inspected `DESIGN-wise.md`, `Project-Research.md`, and all 7 UI reference images in `Reference-images-ss/`.
- Established modular architecture (`frontend/`, `backend/`, `intelligence/`, `data/`, `scripts/`, `docs/`, `tests/`).
- Set up Python 3.12 virtual environment (`backend/.venv`) with FastAPI, SQLAlchemy 2.0, Scikit-learn, Pandas, NumPy, and Google OR-Tools.
- Defined 16 relational SQLite tables with foreign keys, indexes, and idempotent synthetic seeding (`200` beds, `5` departments, `120` staff, `28` inventory items, `365` days of admissions, `30` days of shifts, `180` days of inventory usage).

## Phase 2 — Predictive Intelligence
- Implemented causal time-series feature engineering and chronological ML training/evaluation (`GradientBoostingRegressor` vs `RandomForestRegressor` vs Seasonal Naive baseline).
- Connected ML forecasts to department-aware bed occupancy projections and exponential smoothing inventory depletion models.
- Built deduplicated Alert & Explainable Recommendation sync engine (`intelligence_sync.py`).

## Phase 3 — Optimization & Crisis Simulation
- Implemented Google OR-Tools CP-SAT staffing optimizer enforcing qualification, leave, daily shift, Night-to-Morning rest, and weekly working-hour limits.
- Implemented non-mutating Crisis Simulator operating on isolated state copies and recalculating beds, inventory, OR-Tools feasibility, alerts, and recommendations.

## Phase 4 & 5 — Frontend, Integration, Testing & Documentation
- Built Wise-inspired React + TypeScript + Tailwind + Recharts interface across all 10 routes with accessible native `<dialog>` confirmations and responsive tables.
- Consulted Modern Web Guidance for native `<dialog>`, responsive table semantics, landmarks, and keyboard accessibility.
- Verified with Pytest (`tests/test_bloomhealth.py`) and Vitest (`frontend/src/test/App.test.tsx`).
