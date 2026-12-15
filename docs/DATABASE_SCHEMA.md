# BloomHealth Database Schema

SQLite relational database managed via SQLAlchemy 2.0 (`backend/app/models/`). Foreign keys are enforced (`PRAGMA foreign_keys=ON`).

| Table | Purpose | Key Relationships |
|---|---|---|
| `users` | Demo administrator & coordinator accounts | `1:N` → `administrative_decisions` |
| `departments` | 5 hospital departments (`GEN_MED`, `EMERG`, `SURG`, `PEDS`, `ORTHO`) & thresholds | `1:N` → `beds`, `admissions`, `staff`, `shifts`, `forecast_records`, `alerts`, `recommendations` |
| `beds` | 200 individual beds (`Available`, `Occupied`, `Reserved`, `Cleaning`, `Maintenance`) | `N:1` → `departments` |
| `admissions` | 365 days × 5 departments synthetic daily admission/discharge history | `N:1` → `departments`, unique `(admission_date, department_id)` |
| `staff` | 120 fictional staff members with roles, qualifications, weekly hour limits, cross-training | `N:1` → `departments`, `1:N` → `staff_assignments` |
| `shifts` | 30 days of Morning / Evening / Night slots & minimum staff requirements | `N:1` → `departments`, `1:N` → `staff_assignments` |
| `staff_assignments` | Confirmed and approved proposed shift assignments | `N:1` → `staff`, `N:1` → `shifts` |
| `inventory_items` | 28 medical supply SKUs with stock, safety stock, target stock, and supplier lead time | `1:N` → `inventory_usage` |
| `inventory_usage` | 180 days × 28 items daily usage correlated with hospital admission volume | `N:1` → `inventory_items` |
| `forecast_records` | Persisted 24h / 48h / 72h ML predictions with 80% uncertainty intervals | `N:1` → `departments` |
| `alerts` | Deduplicated operational risk alerts (`dedupe_key`) generated from live calculations | `N:1` → `departments` (nullable) |
| `recommendations` | Explainable recommendations with calculation proof, suggested action & confidence note | `1:N` → `administrative_decisions` |
| `administrative_decisions` | Immutable human audit log (`Approved`, `Rejected`, `Resolved`, rationale, timestamp) | `N:1` → `recommendations`, `N:1` → `users` |
| `optimization_runs` | Persisted Google OR-Tools CP-SAT input summaries, status, and before/after comparisons | — |
| `simulation_runs` | Audit log of non-mutating Crisis Simulator runs | — |
| `system_settings` | Configurable system thresholds and transparency notices | — |
