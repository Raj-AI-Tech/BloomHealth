"""Pydantic schemas for BloomHealth API requests and responses."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class BedStatusUpdate(BaseModel):
    status: Literal["Available", "Occupied", "Reserved", "Cleaning", "Maintenance"]
    notes: Optional[str] = Field(default=None, max_length=255)


class AlertStatusUpdate(BaseModel):
    status: Literal["Open", "Reviewed", "Resolved"]


class RecommendationDecisionCreate(BaseModel):
    decision: Literal["Approved", "Rejected", "Resolved"]
    reviewer_name: Optional[str] = Field(default="Dr. Elena Vance (Demo Admin)", max_length=120)
    explanation: Optional[str] = Field(default=None, max_length=1000)


class OptimizationRunRequest(BaseModel):
    scenario_label: str = Field(default="7-Day Operational Shift Optimization", max_length=120)
    horizon_days: int = Field(default=3, ge=1, le=7)
    allow_slack: bool = True
    apply_proposed: bool = False


class SimulationRunRequest(BaseModel):
    scenario_name: str = Field(default="Custom Crisis Scenario", max_length=120)
    admission_increase_pct: float = Field(default=25.0, ge=-20.0, le=100.0)
    emergency_surge_pct: float = Field(default=30.0, ge=0.0, le=150.0)
    bed_capacity_reduction_pct: float = Field(default=0.0, ge=0.0, le=50.0)
    staff_unavailable_pct: float = Field(default=10.0, ge=0.0, le=60.0)
    supplier_delay_days: int = Field(default=3, ge=0, le=14)
    target_department: str = Field(default="ALL")
    department_demand_boost_pct: float = Field(default=0.0, ge=0.0, le=100.0)


class SettingUpdateRequest(BaseModel):
    updates: Dict[str, str]


class DepartmentThresholdUpdate(BaseModel):
    warning_occupancy_pct: float = Field(ge=50.0, le=99.0)
    critical_occupancy_pct: float = Field(ge=60.0, le=100.0)
    min_staff_morning: int = Field(ge=1, le=30)
    min_staff_evening: int = Field(ge=1, le=30)
    min_staff_night: int = Field(ge=1, le=30)
