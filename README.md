
<div align="center">

<br />

<h1>BloomHealth</h1>

<p><strong>Predict problems. Optimize resources. Improve hospital operations.</strong></p>

<p>
  An AI-powered <strong>Predictive Hospital Intelligence &amp; Dynamic Resource Optimization Platform</strong><br />
  connecting time-series admission forecasting, capacity modeling, inventory depletion tracking,<br />
  Google OR-Tools CP-SAT shift optimization, and non-mutating crisis simulation into one operational command center.
</p>

<p>
  <img src="https://img.shields.io/badge/React-TypeScript-111827?style=for-the-badge&logo=react&logoColor=9FE870" alt="React + TypeScript" />
  <img src="https://img.shields.io/badge/FastAPI-Python-111827?style=for-the-badge&logo=fastapi&logoColor=9FE870" alt="FastAPI + Python" />
  <img src="https://img.shields.io/badge/Scikit--Learn-ML%20Forecasting-163300?style=for-the-badge&logo=scikit-learn&logoColor=9FE870" alt="Scikit-Learn" />
  <img src="https://img.shields.io/badge/OR--Tools-CP--SAT%20Solver-163300?style=for-the-badge" alt="Google OR-Tools" />
  <img src="https://img.shields.io/badge/SQLite-SQLAlchemy-374151?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite + SQLAlchemy" />
</p>

<p>
  <a href="#-command-center--live-preview">Live Preview</a> •
  <a href="#-ml-admission-forecasting--honest-evaluation">ML Forecasting &amp; Metrics</a> •
  <a href="#-core-modules">Core Modules</a> •
  <a href="#-system-architecture">Architecture</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-testing--verification">Testing</a>
</p>

<br />

<img src="docs/assets/screenshots/01-command-center.png" alt="BloomHealth Command Center Overview" width="100%" />

</div>

---

> [!IMPORTANT]
> **Operational Decision-Support Boundary & Synthetic Data Notice**
>
> **BloomHealth is strictly a hospital operations decision-support platform.** It is **not** a disease diagnosis tool, clinical prescription system, patient treatment advisor, or autonomous decision-maker. Every dataset, admission log, bed ledger, staff roster, and inventory SKU in this repository is **100% synthetic demonstration data** generated with deterministic seeds — zero real patient data or PII is ever stored or processed. All ML forecasts, optimization plans, and recommendations require authorized human administrator review.

---

## ✨ Why BloomHealth?

Most hospital operational tools are reactive — they report what already happened or show raw counts right now. **BloomHealth bridges reactive monitoring and proactive readiness** across a single source of truth:

- **24h / 48h / 72h Machine-Learning Demand Forecasts** trained chronologically on 365 days of synthetic department-level admission history (`RandomForestRegressor` vs `GradientBoostingRegressor` benchmarked honestly against a seasonal naive baseline).
- **Department-Aware Bed Capacity Modeling** linking ML admission forecasts directly to operational vs offline maintenance/cleaning beds across 5 hospital departments (`200` total beds / `192` operational).
- **Predictive Medical Inventory Intelligence** combining exponential-smoothing consumption trajectories with ML surge scaling across `28` tracked operational SKUs to detect stockouts before supplier lead times elapse.
- **Constrained Google OR-Tools CP-SAT Optimization** that computes feasible shift reassignments while strictly honoring qualifications, leave status, Night-to-Morning rest rules, and weekly working-hour caps — explicitly reporting infeasibility or capacity deficits rather than inventing invalid schedules.
- **Non-Mutating Hospital Crisis Simulator** for stress-testing surge scenarios, emergency spikes, bed closures, staffing reductions, and supplier delays on an isolated copy of backend state without touching live database records.
- **Explainable Recommendations & Human Audit Trail** detailing the exact evidence and arithmetic behind every suggested action, with persisted administrator Approve / Reject / Resolve decisions.

---

## 🖥️ Command Center & Live Preview

### Operations Overview & Real-Time Analytics

The Command Center consolidates live bed utilization (`160 / 192` operational), 24h ML-predicted admissions (`90.8`), staff coverage (`108 / 120`), SKU health (`10 / 28`), and auto-generated alerts alongside trend charts and the operational activity feed.

<p align="center">
  <img src="docs/assets/screenshots/01b-command-center-analytics.png" alt="Bed Occupancy Trajectory, Resource Availability, and Department Demand" width="100%" />
</p>

---

## 🧠 ML Admission Forecasting & Honest Evaluation

BloomHealth trains and persists real Scikit-learn forecasting models (`intelligence/forecasting/admission_forecaster.py`) using lag features, rolling averages, day-of-week/seasonality encodings, and department indicators — evaluated strictly on a **chronological time-ordered holdout split (no data shuffling)** to prevent future data leakage.

<p align="center">
  <img src="docs/assets/screenshots/02-ml-admission-forecasts.png" alt="Admission Forecasts 24h 48h 72h with 80% Empirical Uncertainty Band" width="100%" />
</p>

### Chronological Holdout Benchmark (`evaluation_report.json`)

| Model / Baseline | Split Strategy | Holdout MAE | Holdout RMSE | Holdout MAPE | vs. Seasonal Baseline |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **RandomForestRegressor (`v1.0.0`)** *(Selected)* | 45-day chronological holdout (`1,530` train / `225` test) | **3.749** | **4.957** | **28.39%** | **+28.75% better** |
| **GradientBoostingRegressor** | 45-day chronological holdout (`1,530` train / `225` test) | 3.867 | 5.148 | 28.74% | +26.51% better |
| **Seasonal Naive Baseline** *(Prior-week same weekday)* | 45-day chronological holdout (`225` test rows) | 5.262 | 7.129 | 40.28% | — |

<details>
<summary><strong>📊 Department-Wise Holdout MAE Breakdown</strong></summary>

| Department | Code | ML Model MAE | Seasonal Baseline MAE |
| :--- | :--- | :---: | :---: |
| **Emergency** | `EMERG` | **4.788** | 6.867 |
| **General Medicine** | `GEN_MED` | **4.249** | 6.044 |
| **Surgery** | `SURG` | **3.917** | 5.267 |
| **Pediatrics** | `PEDS` | **3.377** | 4.489 |
| **Orthopedics** | `ORTHO` | **2.415** | 3.644 |

</details>

<p align="center">
  <img src="docs/assets/screenshots/03-ml-model-evaluation.png" alt="Honest ML Model Evaluation and Department-Wise Breakdown" width="100%" />
</p>

---

## 🧩 Core Modules

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🛏️ Smart Bed Management</h3>
      <p>
        Tracks <code>200</code> synthetic beds across <code>Available</code>, <code>Occupied</code>, <code>Reserved</code>, <code>Cleaning</code>, and <code>Maintenance</code> statuses. Uses ML forecasts to compute department-aware projections:
      </p>
      <p><code>Projected = Occupied + Expected Admissions - Expected Discharges</code></p>
      <img src="docs/assets/screenshots/04-bed-management.png" alt="Smart Bed Management and Predictive Bed Demand" width="100%" />
    </td>
    <td width="50%" valign="top">
      <h3>⚙️ OR-Tools Resource Optimization</h3>
      <p>
        Executes constrained integer optimization via Google OR-Tools CP-SAT across Morning, Evening, and Night shifts — enforcing role/qualification matching, leave eligibility, rest rules, and weekly hour caps with strict infeasibility diagnostics.
      </p>
      <img src="docs/assets/screenshots/05-resource-optimization.png" alt="Google OR-Tools CP-SAT Resource Optimization" width="100%" />
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔥 Non-Mutating Crisis Simulator</h3>
      <p>
        Simulates multi-factor hospital shocks (e.g., <code>+30% Admission Surge</code>, <code>+45% Emergency Spike</code>, supplier delays, staff reductions) on an isolated state snapshot and compares Normal vs Crisis bed gaps, staff deficits, SKU risks, alerts, and OR-Tools recovery side by side.
      </p>
      <img src="docs/assets/screenshots/06-crisis-simulator.png" alt="Hospital Crisis Simulator Normal vs Crisis Comparison" width="100%" />
    </td>
    <td width="50%" valign="top">
      <h3>📦 Medical Inventory Intelligence</h3>
      <p>
        Monitors <code>28</code> hospital supply SKUs using exponential smoothing scaled by the live ML admission multiplier (<code>1.0091x</code>) to compute days remaining, reorder points, safety stock, and lead-time stockout warnings.
      </p>
      <img src="docs/assets/screenshots/07-inventory-intelligence.png" alt="Medical Inventory Intelligence and Stock Register" width="100%" />
    </td>
  </tr>
</table>

### Complete Navigation Suite (10 Integrated Sections)

1. **Overview** — Command Center KPIs, admission & occupancy trajectories, resource readiness, alerts, and audit feed.
2. **Admission Forecasts** — 24h / 48h / 72h ML predictions with 80% empirical holdout uncertainty intervals and model evaluation.
3. **Bed Management** — Live 200-bed grid, validated status transitions, and department-wise shortage risk projections.
4. **Staff Intelligence** — 120 synthetic clinical staff records, shift coverage, and configurable demonstration demand gaps.
5. **Inventory Intelligence** — 28 operational SKUs, depletion timelines, reorder formulas, and lead-time warnings.
6. **Resource Optimization** — Google OR-Tools CP-SAT shift solver with current vs proposed plan diff and human approval workflow.
7. **Crisis Simulator** — Interactive multi-variable stress testing without mutating persistent database tables.
8. **Alerts & Recommendations** — Auto-detected operational alerts and evidence-backed suggestions with persisted audit decisions.
9. **Reports** — Live operational summary reports with date filtering and CSV export.
10. **System Settings** — Synthetic assumptions, capacity thresholds, and demonstration administrator configuration.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A["Synthetic Hospital Data<br/>(365d Admissions • 200 Beds • 120 Staff • 28 SKUs)"] --> B["SQLite + SQLAlchemy<br/>Single Source of Truth"]
    B --> C["Feature Engineering & Preprocessing<br/>(Lags • Rolling Means • Seasonality)"]
    C --> D["Scikit-Learn ML Forecaster<br/>(RandomForestRegressor v1.0.0)"]
    B --> E["Inventory Exponential Smoothing<br/>& Bed Capacity Calculator"]
    D --> E
    E --> F["OR-Tools CP-SAT Optimizer<br/>& Non-Mutating Crisis Simulator"]
    F --> G["Explainable Alert & Recommendation Engine"]
    G --> H["FastAPI REST APIs (/api/*)"]
    H --> I["React + TypeScript + Recharts UI<br/>(Human Administrator Review)"]
```

### Repository Structure

```text
BloomHealth/
├── backend/
│   ├── app/
│   │   ├── api/                 # Versioned FastAPI route handlers (/api/*)
│   │   ├── core/                # Settings, security (JWT / password hashing), logging
│   │   ├── database/            # SQLAlchemy engine, base, deterministic seeding
│   │   ├── models/              # Relational models (hospital, staffing, inventory, intelligence)
│   │   ├── schemas/             # Pydantic v2 request/response contracts
│   │   ├── services/            # Authoritative business logic & ML/OR-Tools orchestration
│   │   └── main.py              # FastAPI application entrypoint
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Reusable UI & Recharts visualization components
│   │   ├── pages/               # All 10 operational views
│   │   ├── services/            # Centralized typed API client
│   │   ├── types/               # TypeScript interfaces aligned with backend schemas
│   │   └── styles/              # Tailwind & design system styles
│   └── package.json
├── intelligence/
│   ├── data_generation/         # Reproducible synthetic hospital dataset generator
│   ├── preprocessing/           # Time-series lag & seasonality feature pipeline
│   ├── forecasting/             # Scikit-learn RandomForest & GradientBoosting trainer/predictor
│   ├── evaluation/              # Chronological holdout evaluation & baseline benchmark
│   ├── inventory_prediction/    # Exponential smoothing consumption & reorder engine
│   ├── optimization/            # Google OR-Tools CP-SAT constrained staffing solver
│   ├── simulation/              # Isolated in-memory crisis simulation engine
│   └── trained_models/          # Persisted joblib model & evaluation_report.json
├── scripts/                     # Setup, synthetic generation, training, & demo runners
├── tests/                       # Automated Pytest backend & integration suite
└── docs/                        # Architecture, DB Schema, API, ML Methodology & Audit Report
```

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router, TanStack Query |
| **Backend API** | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy, SQLite |
| **ML & Data** | Scikit-learn (`RandomForestRegressor`, `GradientBoostingRegressor`), Pandas, NumPy, Joblib |
| **Optimization** | Google OR-Tools (`CP-SAT` constrained solver) |
| **Quality & Testing** | Pytest, Vitest / TypeScript compiler (`tsc`), ESLint |

---

## 🚀 Quick Start

### Option A — One-Click Windows Launch

Run the startup script from the repository root:

```bat
start.bat
```

### Option B — Manual Setup (Backend + ML + Frontend)

#### 1. Backend Setup, Synthetic Data & ML Training

```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cd ..

python scripts/generate_synthetic_data.py
python scripts/train_models.py
python scripts/initialize_database.py
```

Start the FastAPI backend server:

```bash
cd backend
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

> Interactive Swagger API docs are served at `http://127.0.0.1:8000/docs`.

#### 2. Frontend Setup & Dev Server

```bash
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

Open **`http://127.0.0.1:5173/`** in your browser.

---

## ✅ Testing & Verification

Automated tests cover ML chronological evaluation, bed projections, inventory stockout math, staff qualification/rest constraints, OR-Tools optimization feasibility/infeasibility, non-mutating crisis simulations, and live API contracts:

```bash
# Backend & Intelligence Suite (from repo root)
backend\.venv\Scripts\python.exe -m pytest tests/test_bloomhealth.py -v

# Frontend Tests, Typecheck & Production Build (from frontend/)
npm test
npm run build
```

---

## 📚 Documentation

| Document | Description |
| :--- | :--- |
| [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) | End-to-end architecture, module boundaries, and data flow |
| [`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md) | Relational tables, foreign keys, indexes, and constraints |
| [`docs/API_DOCUMENTATION.md`](docs/API_DOCUMENTATION.md) | REST endpoints, request/response contracts, and status codes |
| [`docs/ML_METHODOLOGY.md`](docs/ML_METHODOLOGY.md) | Feature engineering, chronological holdout evaluation, and uncertainty intervals |
| [`docs/CODEBASE_AUDIT_REPORT.md`](docs/CODEBASE_AUDIT_REPORT.md) | Complete engineering audit, bug fixes, and verification results |
| [`docs/DEVELOPMENT_LOG.md`](docs/DEVELOPMENT_LOG.md) | Chronological engineering decisions and milestones |
