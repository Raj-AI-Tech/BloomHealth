"""Hospital Command Center dashboard aggregation service (single source of truth)."""

from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AdministrativeDecision, OptimizationRun, Recommendation, SimulationRun, SystemSetting
from app.services.admission_service import get_admission_forecasts, get_admission_history
from app.services.alert_service import list_alerts
from app.services.bed_service import get_bed_forecasts, list_beds
from app.services.inventory_service import list_inventory_with_forecasts
from app.services.staff_service import get_staff_availability_summary


def get_dashboard_overview(db: Session) -> Dict[str, Any]:
    """
    Aggregate all live backend KPIs, trends, department demand, resource availability,
    active operational alerts, and recent system activity feed.
    """
    beds_data = list_beds(db)
    bed_fc = get_bed_forecasts(db)
    adm_hist = get_admission_history(db, days=21)
    adm_fc = get_admission_forecasts(db)
    staff_data = get_staff_availability_summary(db)
    inv_data = list_inventory_with_forecasts(db)
    alerts_data = list_alerts(db)

    bed_summary = beds_data["summary"]
    h24 = next((h for h in bed_fc["hospital_horizons"] if h["horizon_hours"] == 24), None)
    expected_adm_24h = h24["expected_admissions"] if h24 else 0.0
    projected_occ_pct = h24["projected_occupancy_pct"] if h24 else bed_summary["occupancy_pct"]
    projected_occ_beds = h24["projected_occupancy"] if h24 else bed_summary["occupied_beds"]

    # Combined Admission Trend series: last 14 historical days + next 3 forecast days
    hist_daily = adm_hist["daily_totals"][-14:]
    admission_trend: List[Dict[str, Any]] = [
        {
            "date": row["date"],
            "actual_admissions": row["admissions"],
            "predicted_admissions": None,
            "lower_bound": None,
            "upper_bound": None,
            "type": "Historical",
        }
        for row in hist_daily
    ]
    for fc_row in adm_fc["horizon_summary"]:
        admission_trend.append(
            {
                "date": fc_row["forecast_date"],
                "actual_admissions": None,
                "predicted_admissions": fc_row["predicted_admissions"],
                "lower_bound": fc_row["lower_bound"],
                "upper_bound": fc_row["upper_bound"],
                "type": "Forecast",
            }
        )

    # Bed Occupancy Trend (Current + 24h / 48h / 72h projected vs configured warning threshold)
    warn_setting = db.scalar(select(SystemSetting.value).where(SystemSetting.key == "bed_warning_threshold"))
    try:
        warn_threshold = float(warn_setting) if warn_setting is not None else 85.0
    except ValueError:
        warn_threshold = 85.0

    bed_trend = [
        {
            "label": "Current",
            "occupancy_pct": bed_summary["occupancy_pct"],
            "occupied_beds": bed_summary["occupied_beds"],
            "capacity": bed_summary["operational_beds"],
            "threshold_pct": warn_threshold,
        }
    ]
    for h in bed_fc["hospital_horizons"]:
        bed_trend.append(
            {
                "label": f"+{h['horizon_hours']}h",
                "occupancy_pct": h["projected_occupancy_pct"],
                "occupied_beds": h["projected_occupancy"],
                "capacity": h["operational_capacity"],
                "threshold_pct": warn_threshold,
            }
        )

    # Department Demand & Resource Breakdown
    staff_by_dept = {d["department_code"]: d for d in staff_data["departments"]}
    department_demand = []
    for d in bed_fc["departments"]:
        st = staff_by_dept.get(d["department_code"], {})
        d_h24 = d["horizons"]["24h"]
        department_demand.append(
            {
                "department_code": d["department_code"],
                "department_name": d["department_name"],
                "total_beds": d["total_beds"],
                "operational_capacity": d["operational_capacity"],
                "occupied_beds": d["occupied_beds"],
                "available_beds": d["available_beds"],
                "current_occupancy_pct": d["current_occupancy_pct"],
                "expected_admissions_24h": d_h24["expected_admissions"],
                "projected_occupancy_pct": d_h24["projected_occupancy_pct"],
                "potential_bed_gap": d_h24["potential_bed_gap"],
                "available_staff": st.get("available_staff", 0),
                "staffing_gap_72h": st.get("staffing_gap_next_72h", 0),
                "risk_level": d_h24["risk_level"],
            }
        )

    # Activity Feed from real persisted records (alerts, decisions, optimizations, simulations)
    activity_feed: List[Dict[str, Any]] = []
    if adm_fc["forecasts"]:
        activity_feed.append(
            {
                "id": "fc-latest",
                "event_type": "Forecast Generated",
                "title": f"ML Forecast updated ({adm_fc['forecasts'][0]['model_name']} {adm_fc['forecasts'][0]['model_version']})",
                "detail": f"Next 24h expected admissions: {expected_adm_24h} across 5 departments.",
                "timestamp": adm_fc["forecasts"][0]["generated_at"],
                "severity": "Informational",
            }
        )

    for al in alerts_data["alerts"][:4]:
        activity_feed.append(
            {
                "id": f"al-{al['id']}",
                "event_type": f"{al['category']} Risk",
                "title": al["title"],
                "detail": al["description"],
                "timestamp": al["generated_at"],
                "severity": al["severity"],
            }
        )

    recent_decisions = db.scalars(
        select(AdministrativeDecision).order_by(AdministrativeDecision.decided_at.desc()).limit(3)
    ).all()
    rec_ids = [d.recommendation_id for d in recent_decisions]
    rec_titles: Dict[int, str] = {}
    if rec_ids:
        rec_rows = db.execute(
            select(Recommendation.id, Recommendation.title).where(Recommendation.id.in_(rec_ids))
        ).all()
        rec_titles = {rid: rtitle for rid, rtitle in rec_rows}
    for dec in recent_decisions:
        rec_title = rec_titles.get(dec.recommendation_id)
        activity_feed.append(
            {
                "id": f"dec-{dec.id}",
                "event_type": f"Recommendation {dec.decision}",
                "title": rec_title if rec_title else f"Recommendation #{dec.recommendation_id}",
                "detail": f"{dec.decision} by {dec.reviewer_name}" + (f" — {dec.explanation}" if dec.explanation else ""),
                "timestamp": dec.decided_at.isoformat(),
                "severity": "Positive" if dec.decision == "Approved" else "Informational",
            }
        )

    recent_opts = db.scalars(
        select(OptimizationRun).order_by(OptimizationRun.created_at.desc()).limit(2)
    ).all()
    for opt in recent_opts:
        activity_feed.append(
            {
                "id": f"opt-{opt.id}",
                "event_type": "Optimization Completed",
                "title": f"{opt.run_code}: {opt.status}",
                "detail": f"Unfilled slots: {opt.unfilled_before} -> {opt.unfilled_after} ({opt.reassignments_count} adjustments).",
                "timestamp": opt.created_at.isoformat(),
                "severity": "Positive" if opt.unfilled_after == 0 else "Warning",
            }
        )

    recent_sims = db.scalars(
        select(SimulationRun).order_by(SimulationRun.created_at.desc()).limit(2)
    ).all()
    for sim in recent_sims:
        activity_feed.append(
            {
                "id": f"sim-{sim.id}",
                "event_type": "Crisis Simulation",
                "title": f"{sim.run_code}: {sim.scenario_name}",
                "detail": "Non-mutating scenario run evaluated.",
                "timestamp": sim.created_at.isoformat(),
                "severity": "Informational",
            }
        )

    activity_feed.sort(key=lambda x: x["timestamp"], reverse=True)

    open_alerts = [a for a in alerts_data["alerts"] if a["status"] != "Resolved"]
    pending_recs = len(db.scalars(select(Recommendation).where(Recommendation.decision_status == "Pending")).all())

    return {
        "is_synthetic": True,
        "kpis": {
            "total_beds": bed_summary["total_beds"],
            "operational_beds": bed_summary["operational_beds"],
            "occupied_beds": bed_summary["occupied_beds"],
            "available_beds": bed_summary["available_beds"],
            "cleaning_beds": bed_summary["cleaning_beds"],
            "maintenance_beds": bed_summary["maintenance_beds"],
            "current_occupancy_pct": bed_summary["occupancy_pct"],
            "expected_admissions_24h": expected_adm_24h,
            "projected_occupied_beds_24h": projected_occ_beds,
            "projected_occupancy_pct_24h": projected_occ_pct,
            "total_staff": staff_data["summary"]["total_staff"],
            "available_staff": staff_data["summary"]["available_staff"],
            "staffing_gaps_72h": staff_data["summary"]["total_staffing_gap"],
            "inventory_total": inv_data["summary"]["total_items"],
            "inventory_healthy": inv_data["summary"]["healthy_count"],
            "inventory_warnings": inv_data["summary"]["at_risk_count"],
            "inventory_critical": inv_data["summary"]["critical_count"],
            "active_alerts_count": len(open_alerts),
            "critical_alerts_count": alerts_data["summary"]["critical_open"],
            "pending_recommendations_count": pending_recs,
        },
        "admission_trend": admission_trend,
        "bed_occupancy_trend": bed_trend,
        "department_demand": department_demand,
        "resource_availability": {
            "beds_available_pct": round((bed_summary["available_beds"] / max(1, bed_summary["operational_beds"])) * 100.0, 1),
            "staff_available_pct": round((staff_data["summary"]["available_staff"] / max(1, staff_data["summary"]["total_staff"])) * 100.0, 1),
            "inventory_healthy_pct": round((inv_data["summary"]["healthy_count"] / max(1, inv_data["summary"]["total_items"])) * 100.0, 1),
            "shift_coverage_pct": staff_data["summary"]["shift_coverage_pct"],
        },
        "operational_alerts": open_alerts[:8],
        "activity_feed": activity_feed[:12],
    }
