"""Unified Alert & Explainable Recommendation sync engine driven by live operational calculations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, Set

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Alert, Department, Recommendation
from app.services.bed_service import get_bed_forecasts
from app.services.inventory_service import list_inventory_with_forecasts
from app.services.staff_service import get_staff_availability_summary


def _upsert_alert(
    db: Session,
    dedupe_key: str,
    category: str,
    severity: str,
    title: str,
    description: str,
    source_module: str,
    evidence: Dict[str, Any],
    department_id: int | None,
) -> None:
    existing = db.scalar(select(Alert).where(Alert.dedupe_key == dedupe_key))
    now = datetime.now(timezone.utc)
    if existing:
        existing.severity = severity
        existing.title = title
        existing.description = description
        existing.evidence_json = json.dumps(evidence)
        existing.updated_at = now
        # Re-open only if previously resolved and risk persists? Keep Reviewed/Resolved unless escalated
        if existing.status == "Resolved" and severity == "Critical":
            existing.status = "Open"
    else:
        db.add(
            Alert(
                dedupe_key=dedupe_key,
                category=category,
                severity=severity,
                title=title,
                description=description,
                source_module=source_module,
                evidence_json=json.dumps(evidence),
                department_id=department_id,
                status="Open",
                generated_at=now,
                updated_at=now,
            )
        )


def _upsert_recommendation(
    db: Session,
    dedupe_key: str,
    code_prefix: str,
    category: str,
    severity: str,
    department_id: int | None,
    title: str,
    problem_description: str,
    evidence: Dict[str, Any],
    calculation_detail: str,
    suggested_action: str,
    expected_effect: str,
    confidence_note: str,
) -> None:
    existing = db.scalar(select(Recommendation).where(Recommendation.dedupe_key == dedupe_key))
    if existing:
        existing.severity = severity
        existing.title = title
        existing.problem_description = problem_description
        existing.evidence_json = json.dumps(evidence)
        existing.calculation_detail = calculation_detail
        existing.suggested_action = suggested_action
        existing.expected_effect = expected_effect
        existing.confidence_note = confidence_note
    else:
        max_id = db.scalar(select(func.max(Recommendation.id))) or 0
        pending_in_session = sum(1 for obj in db.new if isinstance(obj, Recommendation))
        rec_code = f"{code_prefix}-{max_id + pending_in_session + 101}"
        db.add(
            Recommendation(
                recommendation_code=rec_code,
                dedupe_key=dedupe_key,
                category=category,
                severity=severity,
                department_id=department_id,
                title=title,
                problem_description=problem_description,
                evidence_json=json.dumps(evidence),
                calculation_detail=calculation_detail,
                suggested_action=suggested_action,
                expected_effect=expected_effect,
                confidence_note=confidence_note,
                decision_status="Pending",
                created_at=datetime.now(timezone.utc),
            )
        )
        db.flush()


def sync_operational_intelligence(db: Session) -> Dict[str, int]:
    """
    Evaluate current bed projections, staffing gaps, and inventory depletion risks,
    updating alerts and explainable recommendations without creating duplicate records.
    """
    dept_map = {d.code: d for d in db.scalars(select(Department)).all()}
    active_alert_keys: Set[str] = set()

    # 1. Bed Capacity & Maintenance Risk Analysis
    bed_fc = get_bed_forecasts(db)
    for dept in bed_fc["departments"]:
        d_code = dept["department_code"]
        d_name = dept["department_name"]
        d_id = dept["department_id"]
        h24 = dept["horizons"]["24h"]
        proj_pct = h24["projected_occupancy_pct"]
        warn_t = dept["warning_threshold_pct"]
        crit_t = dept["critical_threshold_pct"]

        if proj_pct >= warn_t or h24["potential_bed_gap"] > 0:
            sev = "Critical" if (proj_pct >= crit_t or h24["potential_bed_gap"] > 0) else "Warning"
            key = f"bed_capacity:{d_code}"
            active_alert_keys.add(key)
            evidence = {
                "current_occupied": dept["occupied_beds"],
                "expected_admissions_24h": h24["expected_admissions"],
                "expected_discharges_24h": h24["expected_discharges"],
                "operational_capacity": dept["operational_capacity"],
                "cleaning_beds": dept["cleaning_beds"],
                "maintenance_beds": dept["maintenance_beds"],
                "projected_occupancy": h24["projected_occupancy"],
                "projected_occupancy_pct": proj_pct,
            }
            _upsert_alert(
                db=db,
                dedupe_key=key,
                category="Bed Capacity",
                severity=sev,
                title=f"{d_name} projected at {proj_pct}% bed occupancy within 24h",
                description=(
                    f"{dept['occupied_beds']} occupied + {h24['expected_admissions']} predicted admissions "
                    f"- {h24['expected_discharges']} expected discharges = {h24['projected_occupancy']} beds "
                    f"out of {dept['operational_capacity']} operational capacity (threshold {warn_t:.0f}%)."
                ),
                source_module="Smart Bed Management",
                evidence=evidence,
                department_id=d_id,
            )
            _upsert_recommendation(
                db=db,
                dedupe_key=f"rec:{key}",
                code_prefix="REC-BED",
                category="Bed Capacity",
                severity=sev,
                department_id=d_id,
                title=f"Review discharge readiness & EVS turnaround in {d_name}",
                problem_description=f"{d_name} is projected to reach {proj_pct}% occupancy in the next 24 hours.",
                evidence=evidence,
                calculation_detail=(
                    f"{dept['occupied_beds']} + {h24['expected_admissions']} - {h24['expected_discharges']} "
                    f"= {h24['projected_occupancy']} / {dept['operational_capacity']} operational beds ({proj_pct}%)"
                ),
                suggested_action=(
                    f"Prioritize {dept['cleaning_beds']} bed(s) currently in Cleaning status, review upcoming "
                    f"scheduled discharges, and check compatible overflow capacity."
                ),
                expected_effect=f"Potentially restores up to {dept['cleaning_beds']} operational bed(s) and lowers saturation risk.",
                confidence_note="Based on Scikit-learn 24h admission forecast (80% empirical prediction interval) + live bed state.",
            )

    # 2. Staffing Gap Analysis
    staff_summary = get_staff_availability_summary(db)
    for dept_st in staff_summary["departments"]:
        gap = dept_st["staffing_gap_next_72h"]
        if gap > 0:
            d_code = dept_st["department_code"]
            d_name = dept_st["department_name"]
            d_obj = dept_map.get(d_code)
            sev = "Critical" if gap >= 3 else "Warning"
            key = f"staffing_gap:{d_code}"
            active_alert_keys.add(key)
            evidence = {
                "available_staff": dept_st["available_staff"],
                "on_leave": dept_st["on_leave"],
                "required_slots_72h": dept_st["required_slots_next_72h"],
                "filled_slots_72h": dept_st["filled_slots_next_72h"],
                "unfilled_slots": gap,
            }
            _upsert_alert(
                db=db,
                dedupe_key=key,
                category="Staffing",
                severity=sev,
                title=f"{d_name} has {gap} unfilled shift slot(s) in next 72h",
                description=(
                    f"Only {dept_st['filled_slots_next_72h']} of {dept_st['required_slots_next_72h']} required shift slots "
                    f"are covered in {d_name}. {dept_st['on_leave']} staff member(s) are currently on leave."
                ),
                source_module="Intelligent Staff Management",
                evidence=evidence,
                department_id=d_obj.id if d_obj else None,
            )
            _upsert_recommendation(
                db=db,
                dedupe_key=f"rec:{key}",
                code_prefix="REC-STF",
                category="Staffing",
                severity=sev,
                department_id=d_obj.id if d_obj else None,
                title=f"Run OR-Tools shift optimization to close {gap} slot(s) in {d_name}",
                problem_description=f"{d_name} shows {gap} open qualified shift slot(s) across the next 72 hours.",
                evidence=evidence,
                calculation_detail=f"Required {dept_st['required_slots_next_72h']} - Confirmed {dept_st['filled_slots_next_72h']} = {gap} unfilled slots",
                suggested_action="Review OR-Tools constrained reallocation (respecting qualifications, rest rules, and weekly hour limits).",
                expected_effect=f"Covers up to {gap} open slot(s) without violating rest or qualification constraints.",
                confidence_note="Deterministic schedule check against configured synthetic minimum staffing assumptions.",
            )

    # 3. Inventory Depletion & Lead-Time Risk Analysis
    inv_data = list_inventory_with_forecasts(db)
    for item in inv_data["items"]:
        if item["stock_status"] in ("Critical", "Low"):
            sev = "Critical" if item["stock_status"] == "Critical" else "Warning"
            key = f"inventory_risk:{item['item_code']}"
            active_alert_keys.add(key)
            evidence = {
                "item_code": item["item_code"],
                "current_stock": item["current_stock"],
                "predicted_daily_usage": item["predicted_daily_usage"],
                "days_remaining": item["days_remaining"],
                "supplier_lead_time_days": item["supplier_lead_time_days"],
                "reorder_point": item["reorder_point"],
                "suggested_reorder_qty": item["suggested_reorder_qty"],
            }
            _upsert_alert(
                db=db,
                dedupe_key=key,
                category="Inventory",
                severity=sev,
                title=f"{item['name']} at {item['stock_status']} stock ({item['days_remaining']}d remaining)",
                description="; ".join(item["risk_reasons"]) or f"Stock {item['current_stock']} below reorder point {item['reorder_point']}.",
                source_module="Medical Inventory Intelligence",
                evidence=evidence,
                department_id=None,
            )
            if item["stock_status"] == "Critical":
                _upsert_recommendation(
                    db=db,
                    dedupe_key=f"rec:{key}",
                    code_prefix="REC-INV",
                    category="Inventory",
                    severity="Critical",
                    department_id=None,
                    title=f"Approve replenishment order for {item['name']} ({item['suggested_reorder_qty']:.0f} {item['unit']})",
                    problem_description=(
                        f"Current stock ({item['current_stock']:.0f} {item['unit']}) is projected to last {item['days_remaining']} days, "
                        f"which is shorter than or near the {item['supplier_lead_time_days']}-day supplier lead time."
                    ),
                    evidence=evidence,
                    calculation_detail=(
                        f"Days Remaining = {item['current_stock']:.0f} / {item['predicted_daily_usage']:.1f} = {item['days_remaining']}d; "
                        f"Reorder Point = ({item['predicted_daily_usage']:.1f} * {item['supplier_lead_time_days']}) + {item['safety_stock']:.0f} = {item['reorder_point']:.0f}"
                    ),
                    suggested_action=f"Initiate procurement review for {item['suggested_reorder_qty']:.0f} {item['unit']} to restore target stock ({item['target_stock']:.0f}).",
                    expected_effect="Prevents stock-out prior to supplier delivery window.",
                    confidence_note="Exponential smoothing usage forecast scaled by 24h ML admission demand multiplier.",
                )

    # Auto-resolve alerts whose underlying risk condition no longer exists
    open_alerts = db.scalars(select(Alert).where(Alert.status != "Resolved")).all()
    for al in open_alerts:
        if al.dedupe_key not in active_alert_keys:
            al.status = "Resolved"
            al.updated_at = datetime.now(timezone.utc)

    db.commit()
    return {
        "active_alerts_synced": len(active_alert_keys),
    }
