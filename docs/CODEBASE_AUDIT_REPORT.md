# BloomHealth — Complete Codebase Audit, Debugging & Stabilization Report

**Audit Date:** 2026-12-15  
**Scope:** Full-stack audit covering Frontend (`frontend/src`), Backend (`backend/app`), Intelligence Engine (`intelligence/`), Database (`SQLite` + `SQLAlchemy`), Build/Deployment Config (`vite.config.ts`, `vitest.config.ts`, `render.yaml`, `pyproject.toml`), and Automated Tests (`tests/`, `frontend/src/test/`).  
**Constraint Compliance:** Existing UI design, features, and persisted `backend/bloomhealth.db` data were preserved intact.

---

## 1. Project Architecture Inspected

| Layer | Directory / Files Inspected | Responsibility |
|---|---|---|
| Frontend SPA | `frontend/src/{App.tsx,layouts/AppShell.tsx,pages/*,components/*,services/apiClient.ts,types/api.ts}` | 10-route operational portal (React 18 + Vite 6 + Tailwind + Recharts + TanStack Query) |
| FastAPI API Layer | `backend/app/{main.py,api/dependencies.py,api/routes/*.py,schemas/common.py}` | Typed REST endpoints, JWT + demo RBAC dependencies, CORS, exception handling |
| Backend Services | `backend/app/services/*.py`, `backend/app/database/{connection.py,seed.py}` | Business logic, bed demand calculations, alert/recommendation sync, CSV export |
| Database ORM | `backend/app/models/{hospital.py,staffing.py,inventory.py,intelligence.py}` | 16 SQLAlchemy 2.0 relational tables with foreign keys & indexes |
| AI/ML & Optimization | `intelligence/{data_generation,preprocessing,forecasting,inventory_prediction,optimization,simulation}` | Synthetic data, causal time-series features, Scikit-learn regressors, SES inventory, OR-Tools CP-SAT, Crisis Simulator |
| Tooling & Config | `pyproject.toml`, `pyrightconfig.json`, `frontend/tsconfig.json`, `vite.config.ts`, `vitest.config.ts`, `render.yaml` | Static typing, test config, production bundle splitting, cloud deploy config |

---

## 2. Total Issues Identified & Before/After Summary

| Category | Issues Found | Fixed | Retained (Documented) |
|---|---|---|---|
| Critical Logic / Calculation Bugs | 6 | 6 | 0 |
| Database / Consistency Bugs | 4 | 4 | 0 |
| API / Integration Issues | 3 | 3 | 0 |
| Static Type / IDE / Unused Warnings | 33 | 33 | 0 |
| Performance / Query / Bundle Issues | 3 | 3 | 0 |
| Third-Party Library Warnings | 3 | 0 | 3 (upstream packages) |

---

## 3. Critical Logic, AI/ML & Algorithm Fixes

1. **ISO-Week & Night-to-Morning Rest Consistency in Synthetic Data (`intelligence/data_generation/generator.py`)**
   - **Before:** Weekly hour limits were only checked during `[ref_date .. ref_date+6]` and Night-to-Morning rest was not checked during synthetic assignment generation, allowing overlapping ISO-week hours on the prior Monday (`ref_date - 1`).
   - **After:** Enforced `iso_week_hours` per `(staff_code, iso_year, iso_week)` and `prev_night_staff` Night-to-Morning rest rules across all 30 generated days.
2. **OR-Tools Prior-Week Hours & Applied Roster Persistence (`intelligence/optimization/resource_optimizer.py`, `backend/app/services/optimization_service.py`)**
   - **Before:** When optimizing a 3-day window (`horizon_days=3`), confirmed shifts scheduled in the same ISO week *outside* the 3-day window were not subtracted from `max_weekly_hours`, and `apply_proposed=True` did not increment `Staff.assigned_hours_week`.
   - **After:** `_load_optimization_inputs` aggregates `prior_week_hours` from outside `shift_slots` per ISO week and passes it to CP-SAT (`remaining_hrs = max(0, max_hrs - prior_hrs)`), and `apply_proposed=True` persists the added hours on `Staff.assigned_hours_week`.
3. **Crisis Simulator Baseline & Absence Distribution (`intelligence/simulation/crisis_simulator.py`, `backend/app/services/simulation_service.py`)**
   - **Before:** Simulated staff absences disabled `avail_staff[0..n]` sequentially (draining General Medicine first), an `elif` skipped Emergency surge boosts when general admission surge was also >=20%, and normal inventory risk used `demand_multiplier=1.0` instead of the live ML admission demand multiplier.
   - **After:** Absences are distributed round-robin across all departments, bounds are clamped (`0.0..1.0` and `mult >= 0.0`), surge increments apply independently, and `baseline_demand_multiplier` matches `inventory_service.py`.
4. **Prediction Interval Containment (`intelligence/forecasting/admission_forecaster.py`)**
   - **Before:** Unclamped holdout residual quantiles (`q10`, `q90`) could produce `lower_bound > predicted_admissions` if a holdout window slightly underpredicted. Also missing explicit guard for empty `history_df`.
   - **After:** Clamped `q10 = min(0.0, ...)` and `q90 = max(0.0, ...)` guaranteeing `lower_bound <= predicted_admissions <= upper_bound`, and added early `if df.empty: return []` return.

---

## 4. Database, API & Security Fixes

1. **Bed Turnover Reset Bug (`backend/app/services/bed_service.py`)**
   - **Before:** Updating a `Cleaning` or `Maintenance` bed to `Available` while supplying `notes=""` skipped resetting `expected_turnover_hours` to `0.0`.
   - **After:** `expected_turnover_hours` is always set deterministically from `new_status`.
2. **Shift Window Fallback Consistency (`backend/app/services/staff_service.py`, `backend/app/services/optimization_service.py`)**
   - **Before:** `if not upcoming_shifts:` only triggered when zero shifts remained in `[today .. today+2]`, causing partial 1- or 2-day windows near the end of seeded dates.
   - **After:** Falls back cleanly to the latest full `horizon_days` shift dates whenever fewer than `horizon_days * 15` slots exist in `[today .. today+h-1]`.
3. **Settings Threshold Propagation (`backend/app/api/routes/dashboard.py`, `backend/app/services/dashboard_service.py`)**
   - **Before:** Updating `min_staff_*` in System Settings updated `Department` rows without updating upcoming `Shift.required_staff`, and Command Center `bed_occupancy_trend` hardcoded `threshold_pct = 85.0`.
   - **After:** Updating department staffing assumptions propagates to current/future `Shift.required_staff` and syncs alerts; `dashboard_service.py` reads `bed_warning_threshold` from `SystemSetting`.
4. **Collision-Safe IDs (`intelligence_sync.py`, `optimization_service.py`, `simulation_service.py`)**
   - Replaced `len(select(Model.id))` with `func.max(Model.id)` so `REC-*`, `OPT-*`, and `SIM-*` codes remain monotonic.
5. **Security & Error Handling:**
   - Replaced broad `except Exception:` in `alert_service.py` and `recommendation_service.py` with `except json.JSONDecodeError:`.
   - Added startup warning in `backend/app/main.py` if default `SECRET_KEY` is retained when `APP_ENV != "development"`.

---

## 5. TypeScript, IDE & Code Hygiene Fixes

- **SQLAlchemy Relationship Type Annotations:** Added `if TYPE_CHECKING:` imports in `backend/app/models/{hospital.py,intelligence.py,staffing.py}` resolving 12 Pyrefly `unknown-name` errors.
- **Python Import & Interpreter Config:** Added `pyproject.toml` (`[tool.pyrefly]`, `[tool.pyright]`), `pyrightconfig.json`, and `.vscode/settings.json` pointing to `backend/.venv` and `[".", "backend"]`.
- **Vite 6 vs Vitest 2 Config Conflict:** Split `vitest.config.ts` out of `vite.config.ts`, resolving `ts(2769)` on `UserConfigExport`.
- **Strict TypeScript Hygiene:** Enabled `"noUnusedLocals": true` and `"noUnusedParameters": true` in `frontend/tsconfig.json`, removed 13 unused `React` / `vi` imports, and eliminated all 6 `: any` usages in `ReportsPage.tsx` and `SettingsPage.tsx` by adding `ReportsSummaryResponse`, `DepartmentThresholdPayload`, and `getApiErrorMessage`.
- **Unused Python Imports:** Removed 11 unused imports across `common.py`, `admission_service.py`, `dashboard_service.py`, `report_service.py`, `admission_forecaster.py`, `resource_optimizer.py`, and `test_bloomhealth.py`.

---

## 6. Performance Improvements

- **Eliminated N+1 Queries:** Batched `AdministrativeDecision` lookups in `recommendation_service.py` and `Recommendation` title lookups in `dashboard_service.py` using `IN (...)` queries.
- **Route-Level Code Splitting & Bundle Chunking:** Converted all 10 page imports in `frontend/src/App.tsx` to `React.lazy` + `Suspense` and configured `manualChunks` (`vendor`, `charts`) in `frontend/vite.config.ts`, eliminating Vite's `>500 kB` bundle warning (`index` bundle dropped from `825 kB` to `93 kB`).

---

## 7. Automated Tests Executed & Actual Results

| Suite | Command | Result |
|---|---|---|
| Static AST & TS Hygiene Scan | Python AST + TS scan across 46 `.py` & 19 `.ts/.tsx` files | `STATIC_AUDIT_ISSUES=0` |
| Python Bytecode Check | `python -m compileall -q backend\app intelligence scripts tests` | `COMPILEALL_EXIT=0` |
| Backend & Intelligence Tests | `pytest tests/test_bloomhealth.py -v` | **5 passed in 28.12s** (ML forecasting & empty guard, inventory edge cases, OR-Tools constraints & prior weekly hours, crisis simulator extreme bounds & reset, API auth/RBAC/beds/optimization/simulation/CSV integration) |
| Frontend Type Check | `npx tsc --noEmit` + `tsc --noEmit vite.config.ts vitest.config.ts` | **0 errors** |
| Frontend Unit Tests | `npm test` (`vitest run`) | **3 passed** (`src/test/App.test.tsx`) |
| Production Bundle Build | `npm run build` (`tsc -b && vite build`) | **Succeeded with 0 errors and 0 chunk warnings** |

---

## 8. Remaining Known Issues & Intentionally Retained Warnings

- **Intentionally Retained Upstream Warnings (3 in `pytest`):**
  1. `google._upb._message.MessageMapContainer` Python 3.14 `DeprecationWarning` (inside `ortools`/`protobuf` wheel).
  2. `google._upb._message.ScalarMapContainer` Python 3.14 `DeprecationWarning` (inside `ortools`/`protobuf` wheel).
  3. `jose/jwt.py:311` `datetime.utcnow()` `DeprecationWarning` (inside `python-jose` 3.3.0; our own `backend/app/core/security.py` uses timezone-aware `datetime.now(timezone.utc)`).
- **Remaining Operational Note:** `APP_ENV=development` enables the demo administrator convenience header/context for hackathon walkthroughs; before non-demo production deployment, set `APP_ENV=production` and a strong `SECRET_KEY` environment variable.
