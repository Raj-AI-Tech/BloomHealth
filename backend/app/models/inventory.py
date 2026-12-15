"""Medical inventory item and daily usage history models."""

from datetime import date, datetime, timezone
from typing import List

from sqlalchemy import (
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


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class InventoryItem(Base):
    """Consumable operational supply item tracked in hospital inventory."""

    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_code: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    unit: Mapped[str] = mapped_column(String(30), nullable=False)
    current_stock: Mapped[float] = mapped_column(Float, nullable=False)
    avg_daily_usage: Mapped[float] = mapped_column(Float, nullable=False)
    min_stock_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    safety_stock: Mapped[float] = mapped_column(Float, nullable=False)
    target_stock: Mapped[float] = mapped_column(Float, nullable=False)
    supplier_lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False, default=4)
    reorder_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    primary_department: Mapped[str] = mapped_column(String(80), nullable=False, default="All Departments")
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    usage_history: Mapped[List["InventoryUsage"]] = relationship(
        back_populates="item", cascade="all, delete-orphan"
    )


class InventoryUsage(Base):
    """Daily synthetic usage records for each inventory item."""

    __tablename__ = "inventory_usage"
    __table_args__ = (
        UniqueConstraint("usage_date", "item_id", name="uq_usage_date_item"),
        Index("ix_inventory_usage_date_item", "usage_date", "item_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False)
    usage_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    quantity_used: Mapped[float] = mapped_column(Float, nullable=False)
    restock_received: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    item: Mapped["InventoryItem"] = relationship(back_populates="usage_history")
