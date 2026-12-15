"""Deterministic synthetic hospital dataset generator for BloomHealth."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


DEPARTMENTS_SPEC: List[Dict[str, Any]] = [
    {
        "code": "GEN_MED",
        "name": "General Medicine",
        "description": "Inpatient internal medicine and acute medical observation wards (synthetic).",
        "total_beds": 64,
        "wards": ["Ward 3A", "Ward 3B", "Ward 3C"],
        "bed_categories": ["General Ward", "Telemetry"],
        "base_admissions": 18.5,
        "emergency_ratio": 0.42,
        "avg_discharge_rate": 0.27,
        "warning_occupancy_pct": 85.0,
        "critical_occupancy_pct": 95.0,
        "min_staff": {"Morning": 7, "Evening": 6, "Night": 5},
        "target_occupancy": 0.84,
    },
    {
        "code": "EMERG",
        "name": "Emergency",
        "description": "Acute emergency intake, observation bays, and rapid triage capacity (synthetic).",
        "total_beds": 36,
        "wards": ["ED Bay A", "ED Observation", "Trauma Stabilization"],
        "bed_categories": ["Emergency Bay", "High-Dependency"],
        "base_admissions": 23.0,
        "emergency_ratio": 0.88,
        "avg_discharge_rate": 0.58,
        "warning_occupancy_pct": 85.0,
        "critical_occupancy_pct": 95.0,
        "min_staff": {"Morning": 7, "Evening": 7, "Night": 5},
        "target_occupancy": 0.86,
    },
    {
        "code": "SURG",
        "name": "Surgery",
        "description": "Scheduled surgical inpatient wards and post-operative recovery units (synthetic).",
        "total_beds": 44,
        "wards": ["Surgical 4A", "Post-Op Recovery", "Step-Down 4B"],
        "bed_categories": ["Surgical Ward", "High-Dependency"],
        "base_admissions": 13.0,
        "emergency_ratio": 0.22,
        "avg_discharge_rate": 0.29,
        "warning_occupancy_pct": 85.0,
        "critical_occupancy_pct": 95.0,
        "min_staff": {"Morning": 6, "Evening": 5, "Night": 3},
        "target_occupancy": 0.77,
    },
    {
        "code": "PEDS",
        "name": "Pediatrics",
        "description": "Pediatric inpatient care and short-stay family observation (synthetic).",
        "total_beds": 28,
        "wards": ["Pediatric 2A", "Pediatric Obs 2B"],
        "bed_categories": ["Pediatric Ward", "Observation"],
        "base_admissions": 9.0,
        "emergency_ratio": 0.48,
        "avg_discharge_rate": 0.34,
        "warning_occupancy_pct": 85.0,
        "critical_occupancy_pct": 95.0,
        "min_staff": {"Morning": 4, "Evening": 3, "Night": 3},
        "target_occupancy": 0.71,
    },
    {
        "code": "ORTHO",
        "name": "Orthopedics",
        "description": "Orthopedic inpatient care, joint recovery, and mobility unit (synthetic).",
        "total_beds": 28,
        "wards": ["Ortho 5A", "Mobility Wing 5B"],
        "bed_categories": ["Orthopedic Ward", "Rehab Bed"],
        "base_admissions": 9.2,
        "emergency_ratio": 0.30,
        "avg_discharge_rate": 0.31,
        "warning_occupancy_pct": 85.0,
        "critical_occupancy_pct": 95.0,
        "min_staff": {"Morning": 4, "Evening": 3, "Night": 2},
        "target_occupancy": 0.75,
    },
]

INVENTORY_SPEC: List[Tuple[str, str, str, str, float, int, str, float]] = [
    ("INV-001", "Nitrile Examination Gloves (Box/100)", "PPE", "boxes", 145.0, 4, "All Departments", 3.4),
    ("INV-002", "Sterile Surgical Gloves (Pair)", "PPE", "pairs", 92.0, 5, "Surgery", 3.1),
    ("INV-003", "3-Ply Surgical Face Masks (Box/50)", "PPE", "boxes", 110.0, 4, "All Departments", 6.2),
    ("INV-004", "N95 Particulate Respirators (Box/20)", "PPE", "boxes", 48.0, 6, "Emergency", 3.2),
    ("INV-005", "Disposable Isolation Gowns", "PPE", "units", 160.0, 5, "General Medicine", 4.8),
    ("INV-006", "Protective Face Shields", "PPE", "units", 42.0, 5, "Emergency", 8.5),
    ("INV-007", "5mL Sterile Luer-Lock Syringes", "Consumables", "units", 280.0, 3, "All Departments", 7.4),
    ("INV-008", "10mL Sterile Syringes", "Consumables", "units", 190.0, 3, "General Medicine", 8.2),
    ("INV-009", "20G IV Cannula Catheters", "IV & Fluids", "units", 130.0, 4, "Emergency", 4.1),
    ("INV-010", "0.9% Sodium Chloride IV Bag 1000mL", "IV & Fluids", "bags", 115.0, 4, "General Medicine", 3.5),
    ("INV-011", "Lactated Ringer's IV Bag 1000mL", "IV & Fluids", "bags", 84.0, 4, "Surgery", 6.8),
    ("INV-012", "5% Dextrose IV Solution 500mL", "IV & Fluids", "bags", 62.0, 5, "Pediatrics", 7.9),
    ("INV-013", "IV Infusion Tubing Sets", "IV & Fluids", "sets", 140.0, 4, "All Departments", 5.9),
    ("INV-014", "Sterile Gauze Swabs 4x4 (Pack/50)", "Wound Care", "packs", 125.0, 3, "Surgery", 6.5),
    ("INV-015", "Elastic Compression Bandages 10cm", "Wound Care", "rolls", 88.0, 4, "Orthopedics", 4.4),
    ("INV-016", "Transparent Film Dressings", "Wound Care", "units", 155.0, 4, "General Medicine", 8.1),
    ("INV-017", "Adhesive Surgical Tape Rolls", "Wound Care", "rolls", 76.0, 3, "Surgery", 9.0),
    ("INV-018", "Orthopedic Casting Plaster Rolls", "Wound Care", "rolls", 36.0, 6, "Orthopedics", 4.6),
    ("INV-019", "Alcohol-Based Hand Sanitizer 500mL", "Sanitation", "bottles", 64.0, 3, "All Departments", 3.0),
    ("INV-020", "Hospital Surface Disinfectant Wipes (Canister)", "Sanitation", "canisters", 78.0, 4, "All Departments", 5.2),
    ("INV-021", "Chlorhexidine Skin Prep Applicators", "Sanitation", "units", 95.0, 5, "Surgery", 7.3),
    ("INV-022", "Sterile Surgical Sutures Pack", "Surgical Supplies", "packs", 54.0, 6, "Surgery", 4.9),
    ("INV-023", "Disposable Surgical Drape Kits", "Surgical Supplies", "kits", 34.0, 5, "Surgery", 7.6),
    ("INV-024", "Pulse Oximeter Disposable Sensors", "Consumables", "units", 68.0, 5, "Emergency", 3.9),
    ("INV-025", "Oxygen Nasal Cannula Tubing", "Consumables", "units", 102.0, 4, "General Medicine", 6.4),
    ("INV-026", "Blood Collection Vacuum Tubes (Box/100)", "Consumables", "boxes", 45.0, 3, "All Departments", 7.8),
    ("INV-027", "Pediatric Nebulizer Mask Kits", "Consumables", "kits", 32.0, 5, "Pediatrics", 4.2),
    ("INV-028", "Sterile Bedside Dressing Packs", "Wound Care", "packs", 118.0, 4, "General Medicine", 8.4),
]

FIRST_NAMES = [
    "Aarav", "Elena", "Marcus", "Priya", "Lukas", "Nadia", "Hannah", "David",
    "Sofia", "Kieran", "Mei", "Tomas", "Amara", "Owen", "Clara", "Rohan",
    "Freya", "Jonas", "Zara", "Liam", "Ananya", "Noah", "Maya", "Victor",
]

LAST_NAMES = [
    "Patel", "Lindqvist", "Chen", "Okafor", "Reyes", "Kowalski", "Nair", "Berg",
    "Alvarez", "Mercer", "Sato", "Ibrahim", "Vogel", "Silva", "Bhat", "Dahl",
    "Foster", "Kim", "Moreau", "Haddad",
]

DEPT_STAFF_PROFILES = {
    "GEN_MED": [
        ("Registered Nurse", "RN-General", 1.0),
        ("Senior Charge Nurse", "RN-General", 1.25),
        ("Registered Nurse", "RN-General", 1.05),
        ("Registered Nurse", "RN-General", 1.0),
        ("Medical Floor Tech", "Tech-General", 0.85),
    ],
    "EMERG": [
        ("Emergency Nurse", "RN-Emergency", 1.15),
        ("Triage Charge Nurse", "RN-Emergency", 1.3),
        ("Emergency Nurse", "RN-Emergency", 1.1),
        ("Emergency Nurse", "RN-Emergency", 1.15),
        ("Emergency Care Tech", "Tech-Emergency", 0.9),
    ],
    "SURG": [
        ("Surgical Ward Nurse", "RN-Surgical", 1.15),
        ("Perioperative Lead", "RN-Surgical", 1.35),
        ("Surgical Ward Nurse", "RN-Surgical", 1.1),
        ("Surgical Ward Nurse", "RN-Surgical", 1.15),
        ("Surgical Technologist", "Tech-Surgical", 1.0),
    ],
    "PEDS": [
        ("Pediatric Nurse", "RN-Pediatric", 1.15),
        ("Pediatric Charge Nurse", "RN-Pediatric", 1.3),
    ],
    "ORTHO": [
        ("Orthopedic Nurse", "RN-Orthopedic", 1.1),
        ("Orthopedic Lead RN", "RN-Orthopedic", 1.25),
        ("Orthopedic Nurse", "RN-Orthopedic", 1.1),
        ("Orthopedic Technician", "Tech-Orthopedic", 0.95),
    ],
}


@dataclass
class SyntheticDataset:
    departments: List[Dict[str, Any]]
    beds: List[Dict[str, Any]]
    admissions: pd.DataFrame
    staff: List[Dict[str, Any]]
    shifts: List[Dict[str, Any]]
    assignments: List[Dict[str, Any]]
    inventory_items: List[Dict[str, Any]]
    inventory_usage: pd.DataFrame


def generate_synthetic_hospital_data(
    seed: int = 42,
    reference_date: Optional[date] = None,
    admission_days: int = 365,
    usage_days: int = 180,
    shift_past_days: int = 23,
    shift_future_days: int = 7,
) -> SyntheticDataset:
    """Generate a coherent, reproducible synthetic hospital operational dataset."""
    rng = np.random.default_rng(seed)
    ref_date = reference_date or date.today()
    now_ts = datetime.now(timezone.utc)

    # 1. Departments
    departments = []
    for spec in DEPARTMENTS_SPEC:
        departments.append(
            {
                "code": spec["code"],
                "name": spec["name"],
                "description": spec["description"],
                "warning_occupancy_pct": spec["warning_occupancy_pct"],
                "critical_occupancy_pct": spec["critical_occupancy_pct"],
                "min_staff_morning": spec["min_staff"]["Morning"],
                "min_staff_evening": spec["min_staff"]["Evening"],
                "min_staff_night": spec["min_staff"]["Night"],
                "avg_discharge_rate": spec["avg_discharge_rate"],
            }
        )

    # 2. Beds (200 total beds across 5 departments)
    beds: List[Dict[str, Any]] = []
    for spec in DEPARTMENTS_SPEC:
        total = spec["total_beds"]
        n_occupied = int(round(total * spec["target_occupancy"]))
        n_cleaning = max(1, int(round(total * 0.06)))
        n_maintenance = max(1, int(round(total * 0.04)))
        n_reserved = max(1, int(round(total * 0.03)))
        n_available = max(0, total - n_occupied - n_cleaning - n_maintenance - n_reserved)

        statuses = (
            ["Occupied"] * n_occupied
            + ["Cleaning"] * n_cleaning
            + ["Maintenance"] * n_maintenance
            + ["Reserved"] * n_reserved
            + ["Available"] * n_available
        )
        rng.shuffle(statuses)

        for idx in range(total):
            ward = spec["wards"][idx % len(spec["wards"])]
            cat = spec["bed_categories"][idx % len(spec["bed_categories"])]
            st = statuses[idx]
            turnover = 0.0
            note = None
            if st == "Cleaning":
                turnover = float(round(rng.uniform(0.5, 2.0), 1))
                note = "EVS turnover scheduled"
            elif st == "Maintenance":
                turnover = float(round(rng.uniform(6.0, 24.0), 1))
                note = "Preventive equipment check"
            elif st == "Reserved":
                note = "Reserved for incoming transfer"

            beds.append(
                {
                    "bed_code": f"{spec['code'][:3]}-{idx + 1:03d}",
                    "department_code": spec["code"],
                    "ward": ward,
                    "bed_category": cat,
                    "status": st,
                    "notes": note,
                    "expected_turnover_hours": turnover,
                    "last_updated": now_ts - timedelta(minutes=int(rng.uniform(5, 360))),
                }
            )

    # 3. 365 days of historical admissions per department (1,825 rows)
    start_adm = ref_date - timedelta(days=admission_days - 1)
    adm_rows: List[Dict[str, Any]] = []
    for spec in DEPARTMENTS_SPEC:
        dept_code = spec["code"]
        base = spec["base_admissions"]
        em_ratio = spec["emergency_ratio"]
        dis_rate = spec["avg_discharge_rate"]
        prev_anomaly = 0.0

        for d_idx in range(admission_days):
            cur_date = start_adm + timedelta(days=d_idx)
            dow = cur_date.weekday()  # 0=Mon ... 6=Sun
            doy = cur_date.timetuple().tm_yday

            # Day-of-week profile
            if dept_code == "EMERG":
                dow_factor = [1.03, 0.98, 0.96, 1.00, 1.10, 1.15, 1.05][dow]
            elif dept_code == "SURG":
                dow_factor = [1.22, 1.24, 1.18, 1.12, 0.95, 0.55, 0.45][dow]
            elif dept_code == "ORTHO":
                dow_factor = [1.14, 1.16, 1.10, 1.05, 0.98, 0.78, 0.72][dow]
            else:
                dow_factor = [1.12, 1.10, 1.05, 1.02, 0.98, 0.86, 0.82][dow]

            # Annual seasonal wave (winter respiratory surge peak Jan/Dec, lower May/Jun)
            seasonal = 1.0 + 0.16 * math.cos(2 * math.pi * (doy - 15) / 365.25)
            if dept_code == "PEDS":
                seasonal += 0.08 * math.cos(2 * math.pi * (doy - 340) / 365.25)

            # Mild upward operational trend over the year
            trend = 1.0 + 0.05 * (d_idx / max(1, admission_days - 1))

            # Occasional surge episodes with 2-day autocorrelation
            surge = (rng.random() < 0.045)
            if surge:
                surge_boost = float(rng.uniform(0.22, 0.42))
            else:
                surge_boost = 0.0

            ar_noise = 0.42 * prev_anomaly + float(rng.normal(0.0, 0.07))
            prev_anomaly = ar_noise

            expected_mean = max(2.0, base * dow_factor * seasonal * trend * (1.0 + surge_boost + ar_noise))
            total_adm = (max(1, rng.poisson(expected_mean)))

            em_count = int(np.clip(round(total_adm * (em_ratio + (0.12 if surge else 0.0))), 0, total_adm))
            sched_count = total_adm - em_count

            # Discharges track recent admissions + bed turnover rate
            discharge_mean = max(1.0, expected_mean * (0.94 if dow < 5 else 0.85) * (0.85 + 0.3 * dis_rate))
            discharges = (max(0, rng.poisson(discharge_mean)))

            adm_rows.append(
                {
                    "admission_date": cur_date,
                    "department_code": dept_code,
                    "admission_count": total_adm,
                    "emergency_count": em_count,
                    "scheduled_count": sched_count,
                    "discharge_count": discharges,
                    "surge_flag": surge,
                }
            )

    admissions_df = pd.DataFrame(adm_rows)

    # 4. 120 Fictional Staff
    dept_staff_counts = {"GEN_MED": 34, "EMERG": 30, "SURG": 24, "PEDS": 16, "ORTHO": 16}
    shift_types = ["Morning", "Evening", "Night"]
    staff_list: List[Dict[str, Any]] = []
    counter = 1
    for dept_code, count in dept_staff_counts.items():
        profiles = DEPT_STAFF_PROFILES[dept_code]
        for i in range(count):
            fname = FIRST_NAMES[(counter * 3 + i) % len(FIRST_NAMES)]
            lname = LAST_NAMES[(counter * 5 + i) % len(LAST_NAMES)]
            role, qual, cost_idx = profiles[i % len(profiles)]
            pref_shift = shift_types[i % 3]
            on_leave = (i % 13 == 0)  # ~9-10 staff on planned leave
            cross_trained = ""
            if "Nurse" in role and i % 4 == 0:
                cross_map = {
                    "GEN_MED": "EMERG",
                    "EMERG": "GEN_MED",
                    "SURG": "ORTHO",
                    "ORTHO": "SURG",
                    "PEDS": "GEN_MED",
                }
                cross_trained = cross_map[dept_code]

            staff_list.append(
                {
                    "staff_code": f"STF-{counter:03d}",
                    "full_name": f"{fname} {lname}",
                    "department_code": dept_code,
                    "role": role,
                    "qualification": qual,
                    "preferred_shift": pref_shift,
                    "max_weekly_hours": 40 if i % 6 != 0 else 48,
                    "assigned_hours_week": 0,  # populated from upcoming week assignments
                    "is_available": not on_leave,
                    "leave_status": "Approved Leave" if on_leave else "Active",
                    "cross_trained_departments": cross_trained,
                    "hourly_cost_index": cost_idx,
                }
            )
            counter += 1

    # 5. 30 days of Shift slots & realistic Assignments (past 23 days + next 7 days)
    shifts: List[Dict[str, Any]] = []
    assignments: List[Dict[str, Any]] = []
    shift_start = ref_date - timedelta(days=shift_past_days)
    total_shift_days = shift_past_days + shift_future_days

    staff_by_dept: Dict[str, List[Dict[str, Any]]] = {d["code"]: [] for d in departments}
    for s in staff_list:
        staff_by_dept[s["department_code"]].append(s)

    # Track hours per ISO week (staff_code, iso_year, iso_week) across all generated days
    # and prevent Night -> Morning rest violations in synthetic assignments
    iso_week_hours: Dict[tuple, int] = {}
    ref_iso = ref_date.isocalendar()
    prev_night_staff: set[str] = set()

    for day_offset in range(total_shift_days):
        s_date = shift_start + timedelta(days=day_offset)
        s_iso = s_date.isocalendar()
        assigned_today: set[str] = set()
        night_tonight: set[str] = set()

        for spec in DEPARTMENTS_SPEC:
            d_code = spec["code"]
            req_qual = DEPT_STAFF_PROFILES[d_code][0][1]
            pool = [
                s for s in staff_by_dept[d_code]
                if s["is_available"] and s["qualification"] == req_qual
            ]

            for st_type in shift_types:
                req = spec["min_staff"][st_type]
                shifts.append(
                    {
                        "shift_date": s_date,
                        "department_code": d_code,
                        "shift_type": st_type,
                        "duration_hours": 8,
                        "required_staff": req,
                        "required_qualification": req_qual,
                    }
                )

                # Deliberately leave realistic open gaps on tomorrow's / upcoming Emergency Night & Gen Med Evening
                target_fill = req
                if s_date == ref_date + timedelta(days=1):
                    if d_code == "EMERG" and st_type == "Night":
                        target_fill = max(1, req - 2)
                    elif d_code == "GEN_MED" and st_type == "Evening":
                        target_fill = max(1, req - 2)
                    elif d_code == "SURG" and st_type == "Morning":
                        target_fill = max(1, req - 1)
                elif s_date == ref_date and d_code == "EMERG" and st_type == "Night":
                    target_fill = max(1, req - 1)

                # Respect daily single-shift, Night->Morning rest, and ISO-week working-hour cap
                candidates = [
                    s for s in pool
                    if s["staff_code"] not in assigned_today
                    and not (st_type == "Morning" and s["staff_code"] in prev_night_staff)
                    and iso_week_hours.get((s["staff_code"], s_iso.year, s_iso.week), 0) + 8 <= s["max_weekly_hours"]
                ]
                candidates.sort(
                    key=lambda x: (
                        0 if x["preferred_shift"] == st_type else 1,
                        iso_week_hours.get((x["staff_code"], s_iso.year, s_iso.week), 0),
                    )
                )

                chosen = candidates[:target_fill]
                for c in chosen:
                    sc = c["staff_code"]
                    assigned_today.add(sc)
                    if st_type == "Night":
                        night_tonight.add(sc)
                    wk_key = (sc, s_iso.year, s_iso.week)
                    iso_week_hours[wk_key] = iso_week_hours.get(wk_key, 0) + 8
                    if (s_iso.year, s_iso.week) == (ref_iso.year, ref_iso.week):
                        c["assigned_hours_week"] += 8
                    assignments.append(
                        {
                            "staff_code": sc,
                            "shift_date": s_date,
                            "department_code": d_code,
                            "shift_type": st_type,
                            "assignment_status": "Confirmed",
                            "is_proposed": False,
                        }
                    )

        prev_night_staff = night_tonight

    # 6. Inventory Items (28 items) & 180 days of daily usage linked to admissions
    daily_total_adm = (
        admissions_df.groupby("admission_date")["admission_count"].sum().sort_index()
    )
    avg_hosp_adm = float(daily_total_adm.mean())

    inv_start = ref_date - timedelta(days=usage_days - 1)
    inventory_items: List[Dict[str, Any]] = []
    usage_rows: List[Dict[str, Any]] = []

    for idx, (code, name, cat, unit, base_use, lead_days, dept_label, days_cover) in enumerate(INVENTORY_SPEC):
        # Compute 180 days of historical usage linked to hospital admissions
        item_usages: List[float] = []
        for u_idx in range(usage_days):
            u_date = inv_start + timedelta(days=u_idx)
            adm_val = float(daily_total_adm.get(u_date, avg_hosp_adm))
            adm_multiplier = 0.65 + 0.35 * (adm_val / max(1.0, avg_hosp_adm))
            # Recent 14-day slight demand uptick on select critical items
            recent_boost = 1.18 if (u_idx >= usage_days - 14 and idx in {0, 3, 9, 18}) else 1.0
            qty = max(1.0, round(base_use * adm_multiplier * recent_boost * float(rng.uniform(0.90, 1.12)), 1))
            item_usages.append(qty)
            usage_rows.append(
                {
                    "item_code": code,
                    "usage_date": u_date,
                    "quantity_used": qty,
                    "restock_received": float(round(base_use * 7, 0)) if u_idx % 7 == 0 else 0.0,
                }
            )

        avg_daily = round(float(np.mean(item_usages[-30:])), 2)
        safety_stock = round(avg_daily * 2.5, 0)
        min_threshold = round(avg_daily * lead_days, 0)
        target_stock = round(avg_daily * (lead_days + 7), 0)
        current_stock = round(avg_daily * days_cover, 0)
        reorder_qty = max(0.0, round(target_stock - current_stock, 0))

        inventory_items.append(
            {
                "item_code": code,
                "name": name,
                "category": cat,
                "unit": unit,
                "current_stock": current_stock,
                "avg_daily_usage": avg_daily,
                "min_stock_threshold": min_threshold,
                "safety_stock": safety_stock,
                "target_stock": target_stock,
                "supplier_lead_time_days": lead_days,
                "reorder_quantity": reorder_qty,
                "primary_department": dept_label,
                "last_updated": now_ts,
            }
        )

    usage_df = pd.DataFrame(usage_rows)
    return SyntheticDataset(
        departments=departments,
        beds=beds,
        admissions=admissions_df,
        staff=staff_list,
        shifts=shifts,
        assignments=assignments,
        inventory_items=inventory_items,
        inventory_usage=usage_df,
    )


def export_synthetic_csvs(dataset: SyntheticDataset, output_dir: Path) -> None:
    """Persist synthetic CSV artifacts into data/synthetic/ for inspection and reproducibility."""
    output_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(dataset.departments).to_csv(output_dir / "departments.csv", index=False)
    pd.DataFrame(dataset.beds).to_csv(output_dir / "beds.csv", index=False)
    dataset.admissions.to_csv(output_dir / "admissions_history.csv", index=False)
    pd.DataFrame(dataset.staff).to_csv(output_dir / "staff_roster.csv", index=False)
    pd.DataFrame(dataset.shifts).to_csv(output_dir / "shifts.csv", index=False)
    pd.DataFrame(dataset.inventory_items).to_csv(output_dir / "inventory_items.csv", index=False)
    dataset.inventory_usage.to_csv(output_dir / "inventory_usage.csv", index=False)
