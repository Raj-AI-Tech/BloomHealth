"""Medical inventory intelligence and consumption forecasting service."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Admission, ForecastRecord, InventoryItem, InventoryUsage
from intelligence.inventory_prediction.inventory_forecaster import forecast_inventory_item


def _get_admission_demand_multiplier(db: Session) -> float:
    """
    Tie predicted inventory consumption to ML 24h admission forecast vs 30-day historical baseline.
    """
    max_adm_date = db.scalar(select(func.max(Admission.admission_date)))
    if not max_adm_date:
        return 1.0

    # Average total daily admissions over last 30 days
    daily_totals = db.execute(
        select(Admission.admission_date, func.sum(Admission.admission_count))
        .where(Admission.admission_date >= max_adm_date - timedelta(days=29))
        .group_by(Admission.admission_date)
    ).all()
    if not daily_totals:
        return 1.0
    hist_avg_total = sum(float(v) for _, v in daily_totals) / len(daily_totals)

    fc_24_total = db.scalar(
        select(func.sum(ForecastRecord.predicted_admissions)).where(ForecastRecord.horizon_hours == 24)
    )
    if not fc_24_total or hist_avg_total <= 0:
        return 1.0

    # Inventory usage scales partially (35% elasticity) with admission volume
    ratio = float(fc_24_total) / hist_avg_total
    return round(0.65 + 0.35 * ratio, 4)


def list_inventory_with_forecasts(
    db: Session,
    category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Return all inventory items enriched with exponential smoothing depletion forecasts."""
    items = db.scalars(select(InventoryItem).order_by(InventoryItem.item_code.asc())).all()
    usage_rows = db.execute(
        select(InventoryUsage.item_id, InventoryUsage.usage_date, InventoryUsage.quantity_used)
        .order_by(InventoryUsage.item_id.asc(), InventoryUsage.usage_date.asc())
    ).all()

    history_by_item: Dict[int, List[float]] = defaultdict(list)
    last_usage_date: Optional[date] = None
    for item_id, u_date, qty in usage_rows:
        history_by_item[item_id].append(float(qty))
        if last_usage_date is None or u_date > last_usage_date:
            last_usage_date = u_date

    demand_mult = _get_admission_demand_multiplier(db)
    ref_date = last_usage_date or date.today()

    enriched: List[Dict[str, Any]] = []
    status_counts = {"Healthy": 0, "Low": 0, "Critical": 0}
    category_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "low": 0, "critical": 0})

    for item in items:
        item_dict = {
            "id": item.id,
            "item_code": item.item_code,
            "name": item.name,
            "category": item.category,
            "unit": item.unit,
            "current_stock": item.current_stock,
            "avg_daily_usage": item.avg_daily_usage,
            "min_stock_threshold": item.min_stock_threshold,
            "safety_stock": item.safety_stock,
            "target_stock": item.target_stock,
            "supplier_lead_time_days": item.supplier_lead_time_days,
            "primary_department": item.primary_department,
        }
        fc = forecast_inventory_item(
            item=item_dict,
            usage_history=history_by_item.get(item.id, []),
            demand_multiplier=demand_mult,
            supplier_delay_days=0,
            reference_date=ref_date,
        )
        fc["recent_14d_usage"] = [round(v, 1) for v in history_by_item.get(item.id, [])[-14:]]
        fc["last_updated"] = item.last_updated.isoformat()

        st = fc["stock_status"]
        status_counts[st] = status_counts.get(st, 0) + 1
        category_counts[item.category]["total"] += 1
        if st == "Low":
            category_counts[item.category]["low"] += 1
        elif st == "Critical":
            category_counts[item.category]["critical"] += 1

        if category and category != "ALL" and item.category != category:
            continue
        if status and status != "ALL" and st != status:
            continue
        if search:
            q = search.strip().lower()
            if q not in item.name.lower() and q not in item.item_code.lower() and q not in item.category.lower():
                continue

        enriched.append(fc)

    return {
        "is_synthetic": True,
        "admission_demand_multiplier": demand_mult,
        "formulas": {
            "days_remaining": "Current Stock / Predicted Daily Usage",
            "reorder_point": "(Predicted Daily Usage * Supplier Lead Time) + Safety Stock",
            "suggested_reorder_qty": "max(0, Target Stock - Current Stock)",
        },
        "summary": {
            "total_items": len(items),
            "healthy_count": status_counts["Healthy"],
            "low_count": status_counts["Low"],
            "critical_count": status_counts["Critical"],
            "at_risk_count": status_counts["Low"] + status_counts["Critical"],
            "categories": [
                {"category": k, **v} for k, v in sorted(category_counts.items())
            ],
        },
        "items": enriched,
    }
