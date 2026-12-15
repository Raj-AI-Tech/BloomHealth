# BloomHealth
### Predictive Hospital Intelligence & Dynamic Resource Optimization System

**Hackathon Project · Healthcare & MedTech · Problem Statement PS-02**
*Tagline: Predict problems. Optimize resources. Improve hospital operations.*

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Users and Roles](#3-users-and-roles)
4. [System Workflow](#4-system-workflow)
5. [Product Modules](#5-product-modules)
6. [Technology Stack](#6-technology-stack)
7. [System Architecture](#7-system-architecture)
8. [Database Design](#8-database-design)
9. [Algorithms and Intelligence](#9-algorithms-and-intelligence)
10. [Differentiator: Hospital Crisis Simulation](#10-differentiator-hospital-crisis-simulation)
11. [Website Structure](#11-website-structure)
12. [API Design](#12-api-design)
13. [Project Structure](#13-project-structure)
14. [Development Roadmap](#14-development-roadmap)
15. [Team Division](#15-team-division)
16. [Hackathon Demonstration Plan](#16-hackathon-demonstration-plan)
17. [Non-Negotiable Principles](#17-non-negotiable-principles)
18. [Risks and Mitigations](#18-risks-and-mitigations)
19. [Evaluation Metrics](#19-evaluation-metrics)
20. [Future Scope](#20-future-scope)

---

## 1. Executive Summary

BloomHealth is an **AI-powered Hospital Intelligence and Decision Support System**. It uses predictive analytics, machine learning and constrained optimization to help hospitals anticipate demand, identify shortages and make better operational decisions *before* problems become critical.

**Central idea:** Instead of waiting for bed shortages, staff shortages or inventory emergencies to occur, BloomHealth predicts upcoming requirements and recommends operational adjustments in advance.

**Scope boundary:** BloomHealth supports hospital administrators and operational teams. It **does not** diagnose patients, prescribe treatment or make clinical decisions. Every recommendation requires human approval.

### Four core responsibilities

| # | Responsibility |
|---|----------------|
| 1 | Understand the hospital's current operational situation |
| 2 | Predict future hospital demand |
| 3 | Identify potential resource shortages |
| 4 | Recommend optimized resource allocation plans |

---

## 2. Problem Statement

Hospitals face several interconnected operational challenges:

- Unpredictable patient admissions
- Limited bed and facility availability
- Uneven staff distribution
- Medical supply shortages
- Emergency demand fluctuations
- Fragmented information systems
- Delayed operational decisions

BloomHealth brings these data sources into one platform and turns them into forecasts, alerts and explainable recommendations.

---

## 3. Users and Roles

| User | Responsibilities |
|------|------------------|
| Hospital Administrator | Monitors the entire hospital |
| Operations Manager | Manages beds and facilities |
| HR / Staff Coordinator | Monitors staffing and shifts |
| Inventory Manager | Monitors medical supplies |
| Department Head | Views department-specific operations |

> **Prototype approach:** One centralized administrator dashboard with role-specific views.

---

## 4. System Workflow

```
┌─────────────────────────────────────────────────────────────┐
│ 1. HOSPITAL DATA COLLECTION                                 │
│    Admissions · Beds · Staff · Inventory · Historical data  │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. INTELLIGENCE ENGINE                                      │
│    Data processing · Forecasting · Shortage detection       │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. RISK & DEMAND ANALYSIS                                   │
│    Bed shortages · Staff gaps · Inventory risks · Emergency │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. RECOMMENDATION ENGINE                                    │
│    Suggested resource adjustments with explanations         │
└───────────────────────────┬─────────────────────────────────┘
                            ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. ADMINISTRATOR DASHBOARD                                  │
│    Predictions · Alerts · Visualizations · Actions          │
└─────────────────────────────────────────────────────────────┘
```

### Example scenario

A hospital has 100 operational beds. 82 are occupied. Historical records indicate higher admissions tomorrow.

- Predicted additional admissions: **18**
- Expected discharges: **10**

```
Projected Occupancy = 82 + 18 − 10 = 90 beds  →  90% of capacity
```

BloomHealth alerts the administrator and recommends reviewing bed availability, cleaning turnaround, discharge planning and staffing coverage. The administrator reviews the recommendations and approves any operational changes.

---

## 5. Product Modules

Seven modules: five for core operations, one for intelligence and optimization, one for reporting.

### Module 1: Hospital Command Dashboard

The first screen after login. It should act as a real command centre, not just a set of attractive cards.

**Shows:**
- Total hospital capacity, occupied beds, available beds
- Expected patient admissions
- Staff availability
- Inventory shortage alerts
- Critical operational warnings
- Overall hospital status
- Activity feed

**Example alerts:**

| Alert | Status |
|-------|--------|
| Bed capacity may exceed 90% tomorrow | Warning |
| Surgical gloves stock running low | Attention |
| Emergency department demand increasing | Monitor |
| Night-shift staffing gap detected | Warning |

### Module 2: Predictive Admission Forecasting

The machine-learning core of the product.

**Inputs:**
- Previous admission records
- Day of week, month and seasonal patterns
- Historical emergency admissions
- Current admission trends
- External factors, where reliable data is available

**Outputs:**
- 24-hour, 48-hour and 72-hour admission forecasts
- Department-wise demand predictions
- Forecast confidence / prediction intervals
- Historical versus predicted demand charts

> **Key principle:** Show uncertainty. Do not present predictions as guaranteed.

Published research has explored ward-level and room-level occupancy forecasting with time-series models, and combining admission prediction with bed-assignment optimization, supporting the practical relevance of this approach.

### Module 3: Smart Bed & Facility Management

Tracks hospital capacity at bed level.

**Bed statuses:** Available · Occupied · Reserved · Cleaning · Under maintenance

**Features:**
- Filter by department or ward
- Combine current occupancy, predicted admissions and expected discharges to estimate future bed requirements

**Example:** If 20 additional admissions are forecast but only 12 beds are expected to free up, the system raises a capacity warning and may suggest:
- Reviewing discharge planning
- Checking beds awaiting cleaning
- Reviewing available operational capacity
- Evaluating suitable transfers through hospital-approved procedures

### Module 4: Intelligent Staff Allocation

**Monitors:**
- Available staff and scheduled shifts
- Department-wise staffing
- Planned leave and shift overlaps
- Projected staffing gaps

**Prototype optimization considers:**
- Required staffing levels supplied by the hospital
- Staff availability
- Qualifications and role restrictions
- Shift schedules
- Working-hour and rest constraints

It recommends feasible schedules **for administrator approval**.

> **Safety rule:** The module must not assign clinical responsibilities automatically, and must not treat staff with different qualifications as interchangeable.

### Module 5: Medical Inventory Intelligence

Predictive stock management for gloves, masks, syringes, IV fluids, bandages and other hospital-approved consumables.

| Field | Example |
|-------|---------|
| Item | Medical gloves |
| Current stock | 1,200 |
| Average daily usage | 150 |
| Reorder threshold | 500 |
| Supplier lead time | 4 days |

The system estimates future consumption, alerts administrators before stock becomes critical, and recommends replenishment quantities based on projected demand, supplier lead time and safety stock.

### Module 6: Resource Optimization Engine *(major differentiator)*

Many teams will build dashboards with charts and predictions. BloomHealth goes further by **evaluating alternative resource allocation plans**.

| Scenario | Expected result |
|----------|-----------------|
| Current arrangement | Potential capacity shortage |
| Review cleaning turnaround | More beds may become available |
| Adjust approved staffing schedules | Better operational coverage |
| Combined adjustments | Potentially better capacity management |

Uses **Google OR-Tools** to solve a constrained optimization problem.

- **Objective:** Minimize operational shortages and avoidable resource costs
- **Constraints:** Staff qualifications, working hours, available beds, department requirements, inventory availability, hospital policies
- **Presentation:** Original allocation and proposed allocation shown **side by side**

### Module 7: Explainable Intelligence & Reports

Every important recommendation must answer:

1. What problem was detected?
2. What evidence supports it?
3. What is the forecast period?
4. What is the potential impact?
5. What action is suggested?
6. How confident is the prediction?

**Administrator controls:** approve, reject, add a reason, track decision history, export reports.

This gives BloomHealth accountability instead of making it a "black box".

---

## 6. Technology Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Frontend | React + Tailwind CSS | Dashboard, forms, interactive UI |
| Backend | Python + FastAPI | APIs, forecasting integration, business logic |
| Database | PostgreSQL | Operational data and records |
| ML | Scikit-learn (optionally Prophet) | Admission forecasting |
| Optimization | Google OR-Tools | Resource allocation |
| Visualization | Recharts | Forecast graphs and analytics |

No expensive infrastructure is required.

---

## 7. System Architecture

```
            ┌──────────────────────────────────────┐
            │            React Frontend            │
            │ Dashboard · Beds · Staff · Inventory │
            │              · Reports               │
            └──────────────────┬───────────────────┘
                               │  REST API / WebSocket
            ┌──────────────────▼───────────────────┐
            │           FastAPI Backend            │
            │ Auth · Data processing · Business    │
            │ rules · API endpoints                │
            └───────┬──────────┬──────────┬────────┘
                    │          │          │
             ┌──────▼───┐ ┌────▼─────┐ ┌──▼────────┐
             │ ML Engine│ │ Optimizer│ │Alert Engine│
             │Forecasting│ │ OR-Tools │ │  Risk      │
             │          │ │          │ │ notifications│
             └──────┬───┘ └────┬─────┘ └──┬────────┘
                    └──────────┼──────────┘
                        ┌──────▼──────┐
                        │ PostgreSQL  │
                        │ Operational │
                        │    data     │
                        └─────────────┘
```

---

## 8. Database Design

Keep it simple. Start with these tables:

| Table | Information stored |
|-------|--------------------|
| `users` | Admin accounts and roles |
| `departments` | Hospital departments |
| `beds` | Bed IDs, departments, status |
| `admissions` | Synthetic admission history |
| `staff` | Staff roles, qualifications, availability |
| `shifts` | Staff schedules |
| `inventory` | Medical supplies and stock |
| `inventory_usage` | Historical consumption |
| `forecasts` | Predicted demand |
| `alerts` | Detected shortages |
| `recommendations` | Suggested actions |
| `decisions` | Admin approval/rejection history |

> **Data policy:** Use **synthetic records with fictional identifiers** only. Do not use real patient records or personally identifiable health information.

---

## 9. Algorithms and Intelligence

> Simply adding an AI chatbot does not make a project intelligent. BloomHealth needs real prediction and optimization.

### A. Patient Admission Forecasting

**Input features:** historical daily admissions, department, day of week, month, recent trends (lag features, rolling averages), seasonal indicators.

**Processing pipeline:**
1. Clean and organize historical data
2. Create time-based features
3. Train a forecasting model
4. Evaluate against a historical holdout set (time-ordered split, no shuffling)
5. Generate 24h / 48h / 72h predictions with prediction intervals

**Candidate models:**
- Seasonal baseline (e.g., same weekday last week), used for comparison
- Random Forest Regressor
- Gradient Boosting Regressor
- Prophet (interpretable, useful for operational planning in published occupancy research)

**Evaluation:** Compare models by **MAE (Mean Absolute Error)** instead of claiming an arbitrary "accuracy percentage". A model is only worth using if it beats the seasonal baseline.

### B. Bed Shortage Prediction

A transparent mathematical model:

```
Projected Occupancy = Current Occupancy + Expected Admissions − Expected Discharges
Projected Occupancy % = Projected Occupancy / Operational Capacity × 100
```

**Example:** 82 + 18 − 10 = 90 beds → 90% of a 100-bed hospital.

A warning is issued when projected occupancy crosses a **configurable threshold** (for example 85% warning, 95% critical).

**Improvements for accuracy:**
- Compute demand and discharges **per department**
- Account for bed compatibility (e.g., ICU vs general ward)
- Factor in beds in "Cleaning" or "Maintenance" status and their expected return time

### C. Inventory Shortage Prediction

```
Days Remaining = Current Stock / Predicted Daily Usage
Reorder Point  = (Daily Usage × Lead Time) + Safety Stock
```

**Worked example (medical gloves):**

| Quantity | Value |
|----------|-------|
| Current stock | 1,200 |
| Predicted daily usage | 150 |
| Days remaining | 1,200 / 150 = **8 days** |
| Supplier lead time | 4 days |
| Safety stock policy | 3 days of cover = 450 |
| Reorder point | (150 × 4) + 450 = **1,050** |

Stock is only 150 units above the reorder point, so replenishment should be initiated within about one day. Predicted daily usage should be tied to the admission forecast, so higher demand lowers days remaining automatically.

### D. Resource Optimization (OR-Tools)

**Define:** available resources, expected demand, staffing requirements, working-hour constraints, resource compatibility, operational costs.

**Suggested formulation (CP-SAT):**

| Element | Description |
|---------|-------------|
| Decision variables | `x[staff, shift]` ∈ {0,1}: is this staff member assigned to this shift? |
| Hard constraints | Qualification match · Minimum staffing per department/shift · Max weekly hours · Minimum rest between shifts · Approved leave respected |
| Soft constraints | Preferences, shift fairness, overtime cost |
| Objective | Minimize (shortage penalty + overtime/avoidable cost + fairness penalty) |

The engine selects the feasible plan that minimizes the defined objective and shows **original vs proposed** allocation side by side.

> **Critical:** An optimization algorithm must never override clinical judgment, mandatory staffing requirements or hospital policies. Output is always a *recommendation* awaiting approval.

### E. Alert and Recommendation Logic

1. Forecast or inventory change triggers a recalculation
2. Alert engine compares projections with thresholds
3. If a threshold is crossed, a recommendation is generated with evidence, impact, confidence and suggested action
4. Admin approves or rejects with a reason
5. Decision is stored in the audit trail

---

## 10. Differentiator: Hospital Crisis Simulation

The feature that turns the project from a presentation into an interactive demonstration.

**Prompt for judges:** *"What happens if tomorrow the hospital suddenly experiences a 30% increase in patient admissions?"*

### Demand Scenario Simulator

| Control / Output | Example |
|------------------|---------|
| Admission demand increase | +25% (slider) |
| Operational bed capacity | 100 beds |
| Expected demand | 88 |
| Capacity gap | 0 |
| Result | Demand within configured capacity; continue monitoring staffing and facility availability |

> The values above are illustrative with fictional data. In the real platform, scenarios must be calculated by the forecasting engine and operational records, not hardcoded.

### Extension scenarios

- Sudden emergency inflow
- Seasonal admission increase
- Staff unavailability
- Inventory supply delays
- Multiple simultaneous shortages

As the judge changes a scenario, the projected impact **and** the proposed resource plan update immediately.

---

## 11. Website Structure

**BLOOMHEALTH: Admin Portal**

| Page | Purpose |
|------|---------|
| Overview | Hospital command centre |
| Predictions | Admission and demand forecasts |
| Bed Management | Live facility availability |
| Staff Management | Schedules and staffing gaps |
| Inventory | Stock monitoring and predictions |
| Optimization | Resource allocation recommendations |
| Simulation Lab | Test emergency scenarios |
| Alerts | Shortages and operational warnings |
| Reports | Performance and forecast reports |
| Settings | Departments, thresholds and access |

---

## 12. API Design

Suggested contracts, implemented incrementally:

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/dashboard` | Dashboard information |
| GET | `/admissions/forecast` | Admission predictions |
| GET | `/beds` | Bed availability |
| GET | `/staff` | Staff availability |
| GET | `/inventory` | Inventory status |
| GET | `/alerts` | Operational alerts |
| POST | `/simulation/run` | Run a demand scenario |
| POST | `/optimization/run` | Generate allocation plan |
| POST | `/recommendations/{id}/decision` | Approve or reject a recommendation |

---

## 13. Project Structure

```
BLOOMHEALTH/
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── layouts/
│   │   ├── services/
│   │   └── charts/
│   └── package.json
│
├── backend/
│   ├── main.py
│   ├── api/
│   ├── models/
│   ├── database/
│   ├── services/
│   └── requirements.txt
│
├── intelligence/
│   ├── forecasting/
│   ├── optimization/
│   ├── inventory_prediction/
│   └── evaluation/
│
├── data/
│   └── synthetic/
│
└── README.md
```

---

## 14. Development Roadmap

Build in phases, not in one giant prompt. That approach tends to produce inconsistent components, disconnected APIs and fake functionality. Each phase needs clear acceptance criteria and real tests before moving on.

| Phase | Focus | Key deliverables |
|-------|-------|------------------|
| **1. UI & Foundation** | Project setup | React + FastAPI setup, navigation, dashboard, responsive layouts, database schema |
| **2. Operational Management** | CRUD modules | Bed, staff and inventory management; create/update/retrieve APIs |
| **3. Intelligence Engine** | Data and ML | Synthetic historical datasets, admission forecasting models, bed demand calculations, inventory prediction |
| **4. Optimization** | OR-Tools | Allocation constraints, OR-Tools integration, explainable recommendations, approval workflow |
| **5. Simulation & Integration** | Connect everything | Crisis simulator, module integration, scenario testing, calculation validation |
| **6. Final Presentation** | Delivery | Deployment, demo data, PPT, demo rehearsal |

> These are development phases, not fixed time estimates. Adjust depth to the submission deadline.

---

## 15. Team Division

| Member | Responsibility |
|--------|----------------|
| Member 1 | Frontend, UI/UX and dashboard |
| Member 2 | Backend, database and APIs |
| Member 3 | Machine learning and forecasting |
| Member 4 | Optimization, testing and integration |

Everyone should understand the full workflow. The integration owner should regularly test all modules together.

---

## 16. Hackathon Demonstration Plan

| Step | Action | What it shows |
|------|--------|---------------|
| 1 | Open the administrator dashboard | Current occupancy, available beds, staff, inventory |
| 2 | Open the prediction module | 24–72h forecast with historical comparison and uncertainty |
| 3 | Introduce a sudden demand increase | Projected operational impact in the Simulation Lab |
| 4 | Show the optimization engine | Existing vs proposed feasible arrangement |
| 5 | Show explainable recommendations | Why each alert and recommendation was generated |
| 6 | Demonstrate administrator control | Approve / reject with reasons, decision history |

If this runs smoothly, judges see the **entire product lifecycle** rather than disconnected features.

### Demo preparation checklist

- [ ] Seed database with realistic synthetic data
- [ ] Pre-train and save forecasting model, with MAE comparison ready
- [ ] Prepare 2–3 scripted scenarios (e.g., +30% admissions, staff shortage, supplier delay)
- [ ] Test end-to-end flow multiple times
- [ ] Prepare an offline fallback (screenshots or screen recording)
- [ ] Label all data clearly as synthetic

---

## 17. Non-Negotiable Principles

### 1. Actual functionality over fake AI
Do not hardcode predictions and call it machine learning. Use real calculations and a trained, evaluated model. Label simulated data honestly.

### 2. Explainability and privacy
Use synthetic data. Implement access controls, audit logs and data minimization. No real patient information is needed.

### 3. Reliability
Every number on the dashboard must have a traceable source. If inventory changes, the inventory dashboard updates. If the forecast changes, dependent recommendations are recalculated.

---

## 18. Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Synthetic data too clean or unrealistic | Weak, unconvincing forecasts | Add noise, weekday and seasonal patterns, and occasional demand spikes |
| Forecast looks better than it is | Credibility loss | Report MAE against a seasonal baseline; show intervals |
| Over-scoped build | Unfinished modules | Build phase by phase; keep a working end-to-end path early |
| Optimization infeasible | No plan produced | Include slack variables and explain which constraint is blocking |
| Perceived as clinical tool | Compliance and trust concerns | State clearly: operational decision support only, human approval required |
| Live demo failure | Poor presentation | Fallback recording and pre-seeded data |
| Modules drift out of sync | Inconsistent numbers | Single source of truth in the database; recalculate dependents on change |

---

## 19. Evaluation Metrics

| Area | Metric |
|------|--------|
| Admission forecasting | MAE (primary), RMSE, improvement over seasonal baseline, prediction interval coverage |
| Bed shortage alerts | Precision and recall of alerts vs actual threshold breaches on holdout data |
| Inventory prediction | Stock-out events avoided in backtest, forecast error of daily usage |
| Optimization | Unfilled shift requirements before vs after, constraint violations (target 0), overtime reduction |
| System | API response time, recalculation latency, test coverage of calculations |

---

## 20. Future Scope

- Integration with real HMS/EMR systems via standards such as HL7 FHIR (with proper consent and compliance)
- Ward-level and room-level bed assignment optimization
- Multi-hospital network load balancing
- Additional external signals (weather, local events, epidemiological indicators) where reliable data exists
- Mobile alerts for department heads
- Reinforcement of forecasts with online learning and automated model monitoring
- Role-based approvals and multi-step approval chains

---

## Summary

BloomHealth combines **forecasting, optimization and explainability** into a single decision-support platform. Its strength lies in being honest, traceable and human-controlled: predictions show uncertainty, recommendations explain themselves, and administrators always make the final decision.

*All data in the prototype is synthetic and for demonstration purposes only.*