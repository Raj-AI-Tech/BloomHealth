"""Alerts retrieval and status workflow service."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Alert, Department


def list_alerts(
    db: Session,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """List operational alerts with category/severity/status filters and summary counts."""
    stmt = (
        select(Alert, Department.code.label("dept_code"), Department.name.label("dept_name"))
        .outerjoin(Department, Alert.department_id == Department.id)
        .order_by(Alert.generated_at.desc(), Alert.id.desc())
    )
    if category and category != "ALL":
        stmt = stmt.where(Alert.category == category)
    if severity and severity != "ALL":
        stmt = stmt.where(Alert.severity == severity)
    if status and status != "ALL":
        stmt = stmt.where(Alert.status == status)

    rows = db.execute(stmt).all()
    alerts = []
    for al, d_code, d_name in rows:
        try:
            evidence = json.loads(al.evidence_json)
        except json.JSONDecodeError:
            evidence = {}
        alerts.append(
            {
                "id": al.id,
                "dedupe_key": al.dedupe_key,
                "category": al.category,
                "severity": al.severity,
                "title": al.title,
                "description": al.description,
                "source_module": al.source_module,
                "evidence": evidence,
                "department_code": d_code,
                "department_name": d_name or "Hospital-Wide",
                "status": al.status,
                "generated_at": al.generated_at.isoformat(),
                "updated_at": al.updated_at.isoformat(),
            }
        )

    all_alerts = db.scalars(select(Alert)).all()
    return {
        "is_synthetic": True,
        "summary": {
            "total": len(all_alerts),
            "open": sum(1 for a in all_alerts if a.status == "Open"),
            "reviewed": sum(1 for a in all_alerts if a.status == "Reviewed"),
            "resolved": sum(1 for a in all_alerts if a.status == "Resolved"),
            "critical_open": sum(1 for a in all_alerts if a.status != "Resolved" and a.severity == "Critical"),
            "warning_open": sum(1 for a in all_alerts if a.status != "Resolved" and a.severity == "Warning"),
        },
        "alerts": alerts,
    }


def update_alert_status(db: Session, alert_id: int, new_status: str) -> Optional[Dict[str, Any]]:
    """Update alert review/resolution status."""
    al = db.scalar(select(Alert).where(Alert.id == alert_id))
    if not al:
        return None
    al.status = new_status
    al.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(al)
    return {
        "id": al.id,
        "status": al.status,
        "updated_at": al.updated_at.isoformat(),
    }
