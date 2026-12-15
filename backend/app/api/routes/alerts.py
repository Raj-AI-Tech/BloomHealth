"""Operational alerts and explainable recommendation decision routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.dependencies import require_demo_admin
from app.database.connection import get_db
from app.models import User
from app.schemas.common import AlertStatusUpdate, RecommendationDecisionCreate
from app.services.alert_service import list_alerts, update_alert_status
from app.services.recommendation_service import (
    list_recommendations,
    record_recommendation_decision,
)

router = APIRouter(tags=["Alerts & Recommendations"])


@router.get("/alerts")
def read_alerts(
    category: Optional[str] = Query(default="ALL"),
    severity: Optional[str] = Query(default="ALL"),
    status: Optional[str] = Query(default="ALL"),
    db: Session = Depends(get_db),
):
    """List active and historical operational alerts."""
    return list_alerts(db, category=category, severity=severity, status=status)


@router.patch("/alerts/{alert_id}/status")
def patch_alert_status(
    alert_id: int,
    payload: AlertStatusUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_demo_admin),
):
    """Mark an alert as Open, Reviewed, or Resolved."""
    updated = update_alert_status(db, alert_id=alert_id, new_status=payload.status)
    if not updated:
        raise HTTPException(status_code=404, detail="Alert not found.")
    return updated


@router.get("/recommendations")
def read_recommendations(
    status: Optional[str] = Query(default="ALL"),
    category: Optional[str] = Query(default="ALL"),
    db: Session = Depends(get_db),
):
    """List explainable operational recommendations and administrator decision history."""
    return list_recommendations(db, status=status, category=category)


@router.post("/recommendations/{recommendation_id}/decision")
def decide_recommendation(
    recommendation_id: int,
    payload: RecommendationDecisionCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_demo_admin),
):
    """Record an administrator approval, rejection, or resolution decision."""
    reviewer = payload.reviewer_name or admin.full_name
    result = record_recommendation_decision(
        db=db,
        recommendation_id=recommendation_id,
        decision=payload.decision,
        reviewer_name=reviewer,
        explanation=payload.explanation,
        user_id=admin.id,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    return result
