from datetime import datetime

from pydantic import BaseModel


class OrderItemIn(BaseModel):
    sku: str
    name: str
    qty: int
    price: float


class OrderCreate(BaseModel):
    customer_name: str
    items: list[OrderItemIn]


class OrderUpdate(BaseModel):
    customer_name: str | None = None
    items: list[OrderItemIn] | None = None


class OrderOut(BaseModel):
    id: int
    customer_name: str
    items: list[dict]
    total_amount: float
    status: str
    payment_status: str
    inventory_status: str
    # One entry per saga step: {"event": "payment.processed", "changes": {...}, "at": ...}
    status_history: list[dict] = []
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_doc(cls, doc: dict) -> "OrderOut":
        """Mongo keeps the order id in `_id`; the API has always called it `id`."""
        return cls(id=doc["_id"], **{k: v for k, v in doc.items() if k != "_id"})
