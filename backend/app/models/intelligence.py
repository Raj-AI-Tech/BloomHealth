"""Intelligence models: forecasts, alerts, recommendations, decisions, optimization, and simulations."""

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.hospital import Department, User


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ForecastRecord(Base):
    """Persisted ML admission forecasts with uncertainty bounds and model metadata."""

    __tablename__ = "forecast_records"
    __table_args__ = (
        Index("ix_forecast_date_dept", "forecast_date", "department_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    forecast_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    horizon_hours: Mapped[int] = mapped_column(Integer, nullable=False)  # 24, 48, 72
    predicted_admissions: Mapped[float] = mapped_column(Float, nullable=False)
    lower_bound: Mapped[float] = mapped_column(Float, nullable=False)
    upper_bound: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_prediction: Mapped[float] = mapped_column(Float, nullable=False)
    historical_avg: Mapped[float] = mapped_column(Float, nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    department: Mapped["Department"] = relationship(back_populates="forecasts")


class Alert(Base):
    """Operational risk alerts generated strictly from backend calculations."""

    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_status_severity", "status", "severity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    dedupe_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False, index=True)  # Informational, Warning, Critical
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_module: Mapped[str] = mapped_column(String(60), nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    department_id: Mapped[Optional[int]] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="Open", index=True)  # Open, Reviewed, Resolved
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    department: Mapped[Optional["Department"]] = relationship(back_populates="alerts")


class Recommendation(Base):
    """Explainable operational recommendations awaiting authorized human review."""

    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recommendation_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    dedupe_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(24), nullable=False)
    department_id: Mapped[Optional[int]] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    problem_description: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    calculation_detail: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_action: Mapped[str] = mapped_column(Text, nullable=False)
    expected_effect: Mapped[str] = mapped_column(Text, nullable=False)
    confidence_note: Mapped[str] = mapped_column(String(255), nullable=False)
    decision_status: Mapped[str] = mapped_column(String(24), nullable=False, default="Pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    department: Mapped[Optional["Department"]] = relationship(back_populates="recommendations")
    decisions: Mapped[List["AdministrativeDecision"]] = relationship(
        back_populates="recommendation", cascade="all, delete-orphan"
    )


class AdministrativeDecision(Base):
    """Audit trail of human administrator approvals, rejections, and resolutions."""

    __tablename__ = "administrative_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recommendation_id: Mapped[int] = mapped_column(
        ForeignKey("recommendations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    decision: Mapped[str] = mapped_column(String(24), nullable=False)  # Approved, Rejected, Resolved
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    recommendation: Mapped["Recommendation"] = relationship(back_populates="decisions")
    user: Mapped[Optional["User"]] = relationship(back_populates="decisions")


class OptimizationRun(Base):
    """Persisted OR-Tools resource optimization runs and side-by-side comparison."""

    __tablename__ = "optimization_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    scenario_label: Mapped[str] = mapped_column(String(120), nullable=False, default="Current Operational State")
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # Optimal, Feasible, Infeasible
    objective_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unfilled_before: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unfilled_after: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reassignments_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    input_summary_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    result_payload_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SimulationRun(Base):
    """Persisted log of crisis simulation experiments (non-mutating on operational tables)."""

    __tablename__ = "simulation_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    run_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    scenario_name: Mapped[str] = mapped_column(String(120), nullable=False)
    parameters_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    results_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
