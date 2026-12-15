# BloomHealth
### Predictive Hospital Intelligence & Dynamic Resource Optimization Platform

**Tagline:** *Predict problems. Optimize resources. Improve hospital operations.*

> **Important Scope & Data Notice:** BloomHealth is an **operational decision-support prototype** built for healthcare operations planning. It is **NOT** a clinical diagnosis, prescription, or patient treatment tool. Every recommendation requires authorized human review. All hospital data, staff names, inventory counts, and admission histories in this prototype are **100% synthetic**.

---

## Core Capabilities

1. **Hospital Command Center (`/`)**: Real-time backend-driven KPIs across operational beds, 24h ML admission forecasts, projected occupancy, staff availability, inventory health, active operational alerts, and a live activity feed.
2. **AI Admission Forecasting (`/forecasts`)**: Scikit-learn `GradientBoostingRegressor` / `RandomForestRegressor` pipeline trained on 365 days of synthetic department admissions with chronological train/test splitting (no data leakage), MAE/RMSE comparison against a seasonal naive baseline, and 80% empirical holdout prediction intervals across 24h / 48h / 72h horizons.
3. **Smart Bed Management (`/beds`)**: Individual tracking of 200 synthetic beds across 5 departments (`Available`, `Occupied`, `Reserved`, `Cleaning`, `Maintenance`), interactive status updates via modal dialog, and department-aware predictive occupancy (`Occupied + Expected Admissions − Expected Discharges`).
4. **Staff Intelligence (`/staff`)**: 120 fictional staff records with role qualifications, cross-training eligibility, leave protection, working-hour limits, and 72h shift coverage gap detection.
5. **Medical Inventory Intelligence (`/inventory`)**: 28 operational consumable SKUs with 180-day usage history, exponential smoothing usage forecasts scaled by 24h ML admission demand, Days Remaining, Reorder Point, and lead-time stock-out warnings.
6. **Resource Optimization Engine (`/optimization`)**: Real **Google OR-Tools CP-SAT** constrained optimizer that resolves open shift slots while strictly enforcing qualifications, leave status, single-shift-per-day, Night-to-Morning rest periods, and weekly hour limits—reporting honest infeasibility diagnostics when strict capacity cannot cover demand.
7. **Hospital Crisis Simulator (`/simulator`)**: Non-mutating stress-test laboratory operating on an isolated deep copy of backend state. Adjust admission surges, emergency surges, bed capacity reductions, staff absences, and supplier delays to compare **Normal vs Crisis** impact across beds, inventory, alerts, and OR-Tools optimization.
8. **Alerts & Explainable Recommendations (`/alerts`)**: Evidence-backed alerts and recommendations with explicit mathematical formulas, expected effect, confidence notes, and a persisted human approval/rejection/resolution audit trail.
9. **Operational Reports (`/reports`)**: Date-windowed summaries and downloadable CSV exports (`summary`, `admissions`, `beds`, `inventory`).
10. **System Settings (`/settings`)**: Configurable department occupancy thresholds, minimum staffing assumptions, and demo administrator governance.

---

## Quick Start (Windows)

### One-Click Startup
Double-click `start.bat` from the project root, or run it in PowerShell/CMD:
```cmd
start.bat
```
- **Frontend UI:** `http://localhost:5173`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000/docs`

### Manual Startup

**1. Backend Setup & Run**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
cd ..
backend\.venv\Scripts\python.exe scripts\initialize_database.py
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**2. Frontend Setup & Run**
```powershell
cd frontend
npm install
npm run dev
```

### Demo Administrator Account
- **Email:** `admin@bloomhealth.demo`
- **Password:** `bloomhealth-demo`

---

## Running Tests

**Backend, ML, Optimization & API Integration Tests (Pytest):**
```powershell
backend\.venv\Scripts\python.exe -m pytest tests\test_bloomhealth.py -v
```

**Frontend Unit & Component Tests (Vitest):**
```powershell
cd frontend
npm test
```

---

## Documentation
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [ML & Optimization Methodology](docs/ML_METHODOLOGY.md)
- [Development Log](docs/DEVELOPMENT_LOG.md)
