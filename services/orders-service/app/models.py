from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(128))
    items: Mapped[list] = mapped_column(JSON, default=list)  # [{sku, name, qty, price}]
    total_amount: Mapped[float] = mapped_column(Float, default=0.0)

    # pending -> payment_confirmed -> confirmed, or cancelled at any point
    status: Mapped[str] = mapped_column(String(20), default="pending")
    payment_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|ok|failed|refunded
    inventory_status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|ok|failed
    payment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
