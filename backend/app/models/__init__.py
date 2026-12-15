"""Export all SQLAlchemy ORM models so metadata registration is complete."""

from app.models.hospital import Admission, Bed, Department, SystemSetting, User
from app.models.intelligence import (
    AdministrativeDecision,
    Alert,
    ForecastRecord,
    OptimizationRun,
    Recommendation,
    SimulationRun,
)
from app.models.inventory import InventoryItem, InventoryUsage
from app.models.staffing import Shift, Staff, StaffAssignment

__all__ = [
    "User",
    "Department",
    "Bed",
    "Admission",
    "SystemSetting",
    "Staff",
    "Shift",
    "StaffAssignment",
    "InventoryItem",
    "InventoryUsage",
    "ForecastRecord",
    "Alert",
    "Recommendation",
    "AdministrativeDecision",
    "OptimizationRun",
    "SimulationRun",
]
