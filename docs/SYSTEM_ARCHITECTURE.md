# BloomHealth System Architecture

## Overview

BloomHealth follows a modular, layered architecture designed around a single source of truth in the SQLite relational database and Python intelligence engine:

```
Hospital Operational Data (SQLite + SQLAlchemy)
        │
        ▼
Data Processing & Feature Engineering (intelligence/preprocessing)
        │
        ▼
Scikit-Learn Admission Forecaster (intelligence/forecasting)
        │
        ├──▶ Predictive Bed Demand (backend/app/services/bed_service.py)
        ├──▶ Inventory Depletion Engine (intelligence/inventory_prediction)
        └──▶ Google OR-Tools CP-SAT Optimizer (intelligence/optimization)
        │
        ▼
Explainable Alert & Recommendation Sync (backend/app/services/intelligence_sync.py)
        │
        ├──▶ Non-Mutating Crisis Simulator (intelligence/simulation)
        └──▶ FastAPI REST Layer (backend/app/api/routes)
                │
                ▼
        React + TypeScript + Tailwind + Recharts Portal (frontend/src)
```

## Module Responsibilities

- **`intelligence/`**: Pure Python/Pandas/Scikit-learn/OR-Tools domain logic isolated from HTTP and database concerns so every calculation is unit-testable and reusable across both live operations and the non-mutating Crisis Simulator.
- **`backend/app/`**:
  - `core/`: Environment configuration (`pydantic-settings`), JWT/bcrypt security helpers, structured logging.
  - `database/`: SQLAlchemy 2.0 engine, session dependency, and idempotent seeding (`seed.py`).
  - `models/`: 16 relational ORM tables covering users, hospital resources, intelligence outputs, and audit trails.
  - `services/`: Business logic bridging database persistence and `intelligence/` algorithms.
  - `api/routes/`: Typed FastAPI REST endpoints under `/api/*`.
- **`frontend/src/`**:
  - `services/apiClient.ts`: Centralized Axios client with TypeScript contracts (`types/api.ts`) and TanStack Query caching.
  - `layouts/AppShell.tsx`: Responsive Wise-inspired Scandinavian editorial layout (sage `#e8ebe6` canvas, pure white `#ffffff` `24px` rounded cards, deep `#0e0f0c` ink, lime `#9fe870` primary CTAs).
  - `pages/`: 10 integrated operational views with Recharts visualizations and accessible native `<dialog>` confirmations.
