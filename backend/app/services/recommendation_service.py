"""Explainable recommendations and administrator decision audit trail service."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AdministrativeDecision, Department, Recommendation


def list_recommendations(
    db: Session,
    status: Optional[str] = None,
    category: Optional[str] = None,
) -> Dict[str, Any]:
    """List explainable recommendations along with their full human decision audit history."""
    stmt = (
        select(Recommendation, Department.code.label("dept_code"), Department.name.label("dept_name"))
        .outerjoin(Department, Recommendation.department_id == Department.id)
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
    )
    if status and status != "ALL":
        stmt = stmt.where(Recommendation.decision_status == status)
    if category and category != "ALL":
        stmt = stmt.where(Recommendation.category == category)

    rows = db.execute(stmt).all()
    rec_ids = [rec.id for rec, _, _ in rows]
    decisions_by_rec: Dict[int, List[AdministrativeDecision]] = defaultdict(list)
    if rec_ids:
        all_rec_decisions = db.scalars(
            select(AdministrativeDecision)
            .where(AdministrativeDecision.recommendation_id.in_(rec_ids))
            .order_by(AdministrativeDecision.decided_at.desc())
        ).all()
        for dec in all_rec_decisions:
            decisions_by_rec[dec.recommendation_id].append(dec)

    items = []
    for rec, d_code, d_name in rows:
        try:
            evidence = json.loads(rec.evidence_json)
        except json.JSONDecodeError:
            evidence = {}
        decisions = decisions_by_rec.get(rec.id, [])

        items.append(
            {
                "id": rec.id,
                "recommendation_code": rec.recommendation_code,
                "category": rec.category,
                "severity": rec.severity,
                "department_code": d_code,
                "department_name": d_name or "Hospital-Wide",
                "title": rec.title,
                "problem_description": rec.problem_description,
                "evidence": evidence,
                "calculation_detail": rec.calculation_detail,
                "suggested_action": rec.suggested_action,
                "expected_effect": rec.expected_effect,
                "confidence_note": rec.confidence_note,
                "decision_status": rec.decision_status,
                "created_at": rec.created_at.isoformat(),
                "decisions": [
                    {
                        "id": dec.id,
                        "reviewer_name": dec.reviewer_name,
                        "decision": dec.decision,
                        "explanation": dec.explanation,
                        "decided_at": dec.decided_at.isoformat(),
                    }
                    for dec in decisions
                ],
            }
        )

    all_decisions = db.scalars(
        select(AdministrativeDecision).order_by(AdministrativeDecision.decided_at.desc()).limit(30)
    ).all()

    return {
        "is_synthetic": True,
        "human_review_notice": "All recommendations require authorized administrator review. Approving a decision logs authorization without claiming automatic physical execution.",
        "recommendations": items,
        "decision_history": [
            {
                "id": d.id,
                "recommendation_id": d.recommendation_id,
                "reviewer_name": d.reviewer_name,
                "decision": d.decision,
                "explanation": d.explanation,
                "decided_at": d.decided_at.isoformat(),
            }
            for d in all_decisions
        ],
    }


def record_recommendation_decision(
    db: Session,
    recommendation_id: int,
    decision: str,
    reviewer_name: str,
    explanation: Optional[str] = None,
    user_id: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    """Record an administrator's approval, rejection, or resolution decision."""
    rec = db.scalar(select(Recommendation).where(Recommendation.id == recommendation_id))
    if not rec:
        return None

    dec_obj = AdministrativeDecision(
        recommendation_id=rec.id,
        user_id=user_id,
        reviewer_name=reviewer_name,
        decision=decision,
        explanation=explanation,
        decided_at=datetime.now(timezone.utc),
    )
    db.add(dec_obj)
    rec.decision_status = decision
    db.commit()
    db.refresh(dec_obj)

    return {
        "recommendation_id": rec.id,
        "recommendation_code": rec.recommendation_code,
        "decision_status": rec.decision_status,
        "decision_record": {
            "id": dec_obj.id,
            "reviewer_name": dec_obj.reviewer_name,
            "decision": dec_obj.decision,
            "explanation": dec_obj.explanation,
            "decided_at": dec_obj.decided_at.isoformat(),
        },
    }
