"""Staffing models: staff roster, shifts, and shift assignments."""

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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.hospital import Department


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Staff(Base):
    """Fictional hospital staff member with explicit qualifications and limits."""

    __tablename__ = "staff"
    __table_args__ = (
        Index("ix_staff_dept_role", "department_id", "role"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    staff_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(60), nullable=False)
    qualification: Mapped[str] = mapped_column(String(80), nullable=False)
    preferred_shift: Mapped[str] = mapped_column(String(20), nullable=False, default="Morning")
    max_weekly_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=40)
    assigned_hours_week: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    leave_status: Mapped[str] = mapped_column(String(30), nullable=False, default="Active")
    cross_trained_departments: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    hourly_cost_index: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)

    department: Mapped["Department"] = relationship(back_populates="staff_members")
    assignments: Mapped[List["StaffAssignment"]] = relationship(
        back_populates="staff", cascade="all, delete-orphan"
    )


class Shift(Base):
    """Scheduled hospital shift slot per department and date."""

    __tablename__ = "shifts"
    __table_args__ = (
        UniqueConstraint("shift_date", "department_id", "shift_type", name="uq_shift_slot"),
        Index("ix_shifts_date_dept", "shift_date", "department_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    shift_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id", ondelete="CASCADE"), nullable=False)
    shift_type: Mapped[str] = mapped_column(String(20), nullable=False)  # Morning, Evening, Night
    duration_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    required_staff: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    required_qualification: Mapped[str] = mapped_column(String(80), nullable=False, default="Registered Nurse")

    department: Mapped["Department"] = relationship(back_populates="shifts")
    assignments: Mapped[List["StaffAssignment"]] = relationship(
        back_populates="shift", cascade="all, delete-orphan"
    )


class StaffAssignment(Base):
    """Assignment linking a qualified staff member to a shift."""

    __tablename__ = "staff_assignments"
    __table_args__ = (
        UniqueConstraint("staff_id", "shift_id", name="uq_staff_shift"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    staff_id: Mapped[int] = mapped_column(ForeignKey("staff.id", ondelete="CASCADE"), nullable=False)
    shift_id: Mapped[int] = mapped_column(ForeignKey("shifts.id", ondelete="CASCADE"), nullable=False)
    assignment_status: Mapped[str] = mapped_column(String(24), nullable=False, default="Confirmed")
    is_proposed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    staff: Mapped["Staff"] = relationship(back_populates="assignments")
    shift: Mapped["Shift"] = relationship(back_populates="assignments")
