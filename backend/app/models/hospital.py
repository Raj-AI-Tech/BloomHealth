"""Core hospital entities: users, departments, beds, admissions, and system settings."""

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.intelligence import (
        AdministrativeDecision,
        Alert,
        ForecastRecord,
        Recommendation,
    )
    from app.models.staffing import Shift, Staff


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Demo hospital administrator and operational coordinator accounts."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="Hospital Administrator")
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    decisions: Mapped[List["AdministrativeDecision"]] = relationship(back_populates="user")


class Department(Base):
    """Hospital operational departments (synthetic)."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    warning_occupancy_pct: Mapped[float] = mapped_column(Float, default=85.0, nullable=False)
    critical_occupancy_pct: Mapped[float] = mapped_column(Float, default=95.0, nullable=False)
    min_staff_morning: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    min_staff_evening: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    min_staff_night: Mapped[int] = mapped_column(Integer, default=4, nullable=False)
    avg_discharge_rate: Mapped[float] = mapped_column(Float, default=0.22, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    beds: Mapped[List["Bed"]] = relationship(back_populates="department", cascade="all, delete-orphan")
    admissions: Mapped[List["Admission"]] = relationship(back_populates="department", cascade="all, delete-orphan")
    staff_members: Mapped[List["Staff"]] = relationship(back_populates="department")
    shifts: Mapped[List["Shift"]] = relationship(back_populates="department")
    forecasts: Mapped[List["ForecastRecord"]] = relationship(back_populates="department")
    alerts: Mapped[List["Alert"]] = relationship(back_populates="department")
    recommendations: Mapped[List["Recommendation"]] = relationship(back_populates="department")


class Bed(Base):
    """Individual hospital bed tracking operational status and category."""

    __tablename__ = "beds"
    __table_args__ = (
        Index("ix_beds_dept_status", "department_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    bed_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    ward: Mapped[str] = mapped_column(String(60), nullable=False)
    bed_category: Mapped[str] = mapped_column(String(40), nullable=False, default="General Ward")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="Available", index=True)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    expected_turnover_hours: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    department: Mapped["Department"] = relationship(back_populates="beds")


class Admission(Base):
    """Daily synthetic admission and discharge aggregates per department."""

    __tablename__ = "admissions"
    __table_args__ = (
        UniqueConstraint("admission_date", "department_id", name="uq_admission_date_dept"),
        Index("ix_admissions_date_dept", "admission_date", "department_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    admission_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    admission_count: Mapped[int] = mapped_column(Integer, nullable=False)
    emergency_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scheduled_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    discharge_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    surge_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    department: Mapped["Department"] = relationship(back_populates="admissions")


class SystemSetting(Base):
    """Configurable thresholds and synthetic operational assumptions."""

    __tablename__ = "system_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
