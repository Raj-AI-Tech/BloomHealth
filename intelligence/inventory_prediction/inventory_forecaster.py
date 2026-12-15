"""Predictive inventory depletion & reorder point calculations."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import numpy as np


def compute_exponential_smoothing_usage(usage_series: List[float], alpha: float = 0.32) -> float:
    """
    Simple exponential smoothing (SES) over historical daily usage.
    Handles empty or zero-usage series cleanly.
    """
    if not usage_series:
        return 0.0
    level = float(usage_series[0])
    for val in usage_series[1:]:
        level = alpha * float(val) + (1.0 - alpha) * level
    return max(0.0, float(level))


def forecast_inventory_item(
    item: Dict[str, Any],
    usage_history: List[float],
    demand_multiplier: float = 1.0,
    supplier_delay_days: int = 0,
    reference_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Calculate predicted daily usage, days remaining, reorder point, suggested reorder qty,
    and risk status for a single inventory item.

    Formulas:
      Days Remaining = Current Stock / Predicted Daily Usage
      Reorder Point = (Expected Daily Usage * Effective Lead Time) + Safety Stock
      Suggested Reorder Quantity = max(0, Target Stock - Current Stock)
    """
    ref_date = reference_date or date.today()
    current_stock = max(0.0, float(item["current_stock"]))
    safety_stock = max(0.0, float(item["safety_stock"]))
    target_stock = max(0.0, float(item["target_stock"]))
    min_threshold = max(0.0, float(item["min_stock_threshold"]))
    base_lead = max(0, int(item["supplier_lead_time_days"]))
    effective_lead = base_lead + max(0, int(supplier_delay_days))

    if usage_history:
        ses_usage = compute_exponential_smoothing_usage(usage_history)
        rolling_7 = float(np.mean(usage_history[-7:]))
        rolling_30 = float(np.mean(usage_history[-30:]))
        # Blend SES with 7-day average for responsive yet stable forecast
        base_predicted = 0.65 * ses_usage + 0.35 * rolling_7
        trend_pct = ((rolling_7 - rolling_30) / max(0.01, rolling_30)) * 100.0 if rolling_30 > 0 else 0.0
    else:
        base_predicted = max(0.0, float(item.get("avg_daily_usage", 0.0)))
        rolling_7 = base_predicted
        rolling_30 = base_predicted
        trend_pct = 0.0

    predicted_daily_usage = round(max(0.0, base_predicted * max(0.0, demand_multiplier)), 2)

    if predicted_daily_usage <= 0.0:
        days_remaining: Optional[float] = None
        predicted_depletion_date: Optional[str] = None
    else:
        days_remaining = round(current_stock / predicted_daily_usage, 1)
        depletion_dt = ref_date + timedelta(days=int(round(days_remaining)))
        predicted_depletion_date = depletion_dt.isoformat()

    reorder_point = round((predicted_daily_usage * effective_lead) + safety_stock, 1)
    suggested_reorder_qty = round(max(0.0, target_stock - current_stock), 1)

    # Risk classification
    unusual_spike = trend_pct >= 15.0
    lead_time_risk = days_remaining is not None and days_remaining <= effective_lead
    below_min = current_stock <= min_threshold
    below_reorder = current_stock <= reorder_point

    if current_stock <= 0 or lead_time_risk or below_min:
        stock_status = "Critical"
    elif below_reorder or (days_remaining is not None and days_remaining <= effective_lead + 2.5):
        stock_status = "Low"
    else:
        stock_status = "Healthy"

    risk_reasons: List[str] = []
    if current_stock <= 0:
        risk_reasons.append("Stockout: 0 units remaining.")
    if lead_time_risk and days_remaining is not None:
        risk_reasons.append(
            f"Depletion ({days_remaining}d) may occur before supplier lead time ({effective_lead}d)."
        )
    if below_min:
        risk_reasons.append(f"Current stock ({current_stock:.0f}) is at/below minimum threshold ({min_threshold:.0f}).")
    elif below_reorder:
        risk_reasons.append(f"Current stock ({current_stock:.0f}) is below reorder point ({reorder_point:.0f}).")
    if unusual_spike:
        risk_reasons.append(f"Recent 7-day usage increased +{trend_pct:.1f}% vs 30-day average.")

    return {
        "item_id": item.get("id"),
        "item_code": item["item_code"],
        "name": item["name"],
        "category": item["category"],
        "unit": item["unit"],
        "primary_department": item.get("primary_department", "All Departments"),
        "current_stock": round(current_stock, 1),
        "avg_daily_usage": round(float(item.get("avg_daily_usage", predicted_daily_usage)), 2),
        "predicted_daily_usage": predicted_daily_usage,
        "usage_trend_pct": round(trend_pct, 1),
        "days_remaining": days_remaining,
        "predicted_depletion_date": predicted_depletion_date,
        "min_stock_threshold": round(min_threshold, 1),
        "safety_stock": round(safety_stock, 1),
        "target_stock": round(target_stock, 1),
        "supplier_lead_time_days": base_lead,
        "effective_lead_time_days": effective_lead,
        "reorder_point": reorder_point,
        "suggested_reorder_qty": suggested_reorder_qty,
        "stock_status": stock_status,
        "risk_reasons": risk_reasons,
    }
