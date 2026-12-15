"""Medical inventory status and depletion forecast routes."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.inventory_service import list_inventory_with_forecasts

router = APIRouter(prefix="/inventory", tags=["Inventory Intelligence"])


@router.get("")
def read_inventory(
    category: Optional[str] = Query(default="ALL"),
    status: Optional[str] = Query(default="ALL"),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """List inventory items with stock levels, par thresholds, and forecast calculations."""
    return list_inventory_with_forecasts(db, category=category, status=status, search=search)


@router.get("/forecast")
def read_inventory_forecast(
    category: Optional[str] = Query(default="ALL"),
    status: Optional[str] = Query(default="ALL"),
    db: Session = Depends(get_db),
):
    """Return inventory depletion forecasts and suggested reorder quantities."""
    return list_inventory_with_forecasts(db, category=category, status=status)
