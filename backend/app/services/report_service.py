"""Operational reports summary and CSV export service."""

from __future__ import annotations

import csv
import io
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.services.admission_service import get_admission_forecasts, get_admission_history
from app.services.alert_service import list_alerts
from app.services.bed_service import get_bed_forecasts
from app.services.inventory_service import list_inventory_with_forecasts
from app.services.optimization_service import list_optimization_runs
from app.services.recommendation_service import list_recommendations
from app.services.staff_service import get_staff_availability_summary


def get_reports_summary(db: Session, days: int = 30) -> Dict[str, Any]:
    """Assemble comprehensive operational report from persisted and calculated backend data."""
    adm_hist = get_admission_history(db, days=days)
    adm_fc = get_admission_forecasts(db)
    bed_fc = get_bed_forecasts(db)
    staff_sum = get_staff_availability_summary(db)
    inv_data = list_inventory_with_forecasts(db)
    opt_runs = list_optimization_runs(db, limit=5)
    alerts = list_alerts(db)
    recs = list_recommendations(db)

    return {
        "is_synthetic": True,
        "report_window_days": days,
        "admissions": adm_hist["daily_totals"],
        "forecasts": adm_fc["horizon_summary"],
        "model_evaluation": adm_fc["evaluation"],
        "bed_utilization": bed_fc["departments"],
        "staffing": staff_sum,
        "inventory": inv_data["items"],
        "inventory_summary": inv_data["summary"],
        "optimization_runs": opt_runs,
        "alerts_summary": alerts["summary"],
        "alerts": alerts["alerts"][:20],
        "recommendations": recs["recommendations"][:20],
    }


def generate_report_csv(db: Session, report_type: str = "summary", days: int = 30) -> str:
    """Export requested operational report section to standards-compliant CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf)

    if report_type == "admissions":
        hist = get_admission_history(db, days=days)
        writer.writerow(["Notice", "Synthetic Hackathon Data - Not Real Patient Records"])
        writer.writerow(["Date", "Department", "Admissions", "Emergency", "Scheduled", "Discharges", "Surge"])
        for r in hist["records"]:
            writer.writerow([
                r["date"], r["department_name"], r["admission_count"],
                r["emergency_count"], r["scheduled_count"], r["discharge_count"], r["surge_flag"],
            ])
    elif report_type == "inventory":
        inv = list_inventory_with_forecasts(db)
        writer.writerow(["Notice", "Synthetic Hackathon Data"])
        writer.writerow([
            "Item Code", "Name", "Category", "Stock", "Unit", "Predicted Daily Usage",
            "Days Remaining", "Lead Time (d)", "Reorder Point", "Suggested Reorder", "Status",
        ])
        for it in inv["items"]:
            writer.writerow([
                it["item_code"], it["name"], it["category"], it["current_stock"], it["unit"],
                it["predicted_daily_usage"], it["days_remaining"], it["supplier_lead_time_days"],
                it["reorder_point"], it["suggested_reorder_qty"], it["stock_status"],
            ])
    elif report_type == "beds":
        beds = get_bed_forecasts(db)
        writer.writerow(["Notice", "Synthetic Hackathon Data"])
        writer.writerow([
            "Department", "Total Beds", "Operational Capacity", "Occupied", "Available",
            "Cleaning", "Maintenance", "Current %", "24h Forecast Adm", "24h Projected Occ %", "24h Gap",
        ])
        for d in beds["departments"]:
            h24 = d["horizons"]["24h"]
            writer.writerow([
                d["department_name"], d["total_beds"], d["operational_capacity"],
                d["occupied_beds"], d["available_beds"], d["cleaning_beds"], d["maintenance_beds"],
                d["current_occupancy_pct"], h24["expected_admissions"], h24["projected_occupancy_pct"],
                h24["potential_bed_gap"],
            ])
    else:
        summary = get_reports_summary(db, days=days)
        writer.writerow(["BloomHealth Operational Intelligence Report (Synthetic Demo Data)"])
        writer.writerow([])
        writer.writerow(["Department Capacity Summary"])
        writer.writerow(["Department", "Operational Beds", "Occupied", "Current %", "24h Projected %", "24h Bed Gap"])
        for d in summary["bed_utilization"]:
            h24 = d["horizons"]["24h"]
            writer.writerow([
                d["department_name"], d["operational_capacity"], d["occupied_beds"],
                d["current_occupancy_pct"], h24["projected_occupancy_pct"], h24["potential_bed_gap"],
            ])
        writer.writerow([])
        writer.writerow(["Inventory Risks"])
        writer.writerow(["Item Code", "Name", "Stock", "Days Remaining", "Reorder Qty", "Status"])
        for it in summary["inventory"]:
            if it["stock_status"] != "Healthy":
                writer.writerow([
                    it["item_code"], it["name"], it["current_stock"],
                    it["days_remaining"], it["suggested_reorder_qty"], it["stock_status"],
                ])
        writer.writerow([])
        writer.writerow(["Active Alerts & Recommendations"])
        writer.writerow(["Severity", "Category", "Department", "Title", "Status"])
        for al in summary["alerts"]:
            writer.writerow([al["severity"], al["category"], al["department_name"], al["title"], al["status"]])

    return buf.getvalue()
