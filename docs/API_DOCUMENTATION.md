# BloomHealth REST API Documentation

All endpoints are served under `/api` (interactive OpenAPI docs available at `http://127.0.0.1:8000/docs`).

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service, SQLite, and trained ML model readiness check |
| `POST` | `/api/auth/login` | Demo administrator JWT login |
| `GET` | `/api/auth/me` | Current authenticated user profile |
| `GET` | `/api/dashboard` | Live command center KPIs, trends, department demand, alerts & activity feed |
| `GET` | `/api/departments` | Department list and configured alert/staffing thresholds |
| `PATCH` | `/api/departments/{id}/thresholds` | Update department thresholds & re-sync alerts |
| `GET` | `/api/admissions/history` | Historical daily admissions (`department`, `days`) |
| `GET` | `/api/admissions/forecast` | 24h/48h/72h ML predictions + chronological evaluation report |
| `POST` | `/api/admissions/forecast/refresh` | Re-run ML inference (or retrain with `?retrain=true`) |
| `GET` | `/api/beds` | Filterable bed list (`department`, `status`, `search`) + summary counts |
| `GET` | `/api/beds/forecast` | Department-aware 24h/48h/72h projected occupancy & gap analysis |
| `PATCH` | `/api/beds/{bed_id}/status` | Update bed status & recalculate dependent alerts/recommendations |
| `GET` | `/api/staff` | Filterable staff roster with qualifications & weekly hours |
| `GET` | `/api/staff/availability` | Availability summary and 72h shift coverage gaps |
| `GET` | `/api/staff/shifts` | Shift schedule slots & assigned staff |
| `GET` | `/api/inventory` | Inventory stock register with exponential smoothing depletion forecasts |
| `GET` | `/api/inventory/forecast` | Predictive inventory risk and reorder recommendations |
| `GET` | `/api/alerts` | Operational alerts (`category`, `severity`, `status`) |
| `PATCH` | `/api/alerts/{alert_id}/status` | Mark alert `Open`, `Reviewed`, or `Resolved` |
| `GET` | `/api/recommendations` | Explainable recommendations & decision audit history |
| `POST` | `/api/recommendations/{id}/decision` | Record `Approved`, `Rejected`, or `Resolved` decision with explanation |
| `POST` | `/api/optimization/run` | Execute Google OR-Tools CP-SAT staffing optimization |
| `GET` | `/api/optimization/runs` | List persisted optimization runs |
| `GET` | `/api/optimization/{run_id}` | Fetch specific optimization run details |
| `POST` | `/api/simulation/run` | Run non-mutating Crisis Simulation across all modules |
| `GET` | `/api/simulation/history` | List recent simulation runs |
| `GET` | `/api/reports/summary` | Comprehensive operational report payload |
| `GET` | `/api/reports/export` | Download CSV report (`report_type=summary\|admissions\|beds\|inventory`) |
| `GET` | `/api/settings` | List persisted system settings |
| `PATCH` | `/api/settings` | Update persisted system settings |
