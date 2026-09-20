from datetime import datetime

from pydantic import BaseModel


class PaymentCreate(BaseModel):
    order_id: int
    amount: float
    method: str = "card"


class PaymentUpdate(BaseModel):
    # Status changes always go through /approve, /reject or /refund — never a raw PATCH — so
    # every transition publishes the event that keeps orders-service (and the dashboard) in
    # sync. Only genuinely side-effect-free fields are editable here.
    method: str | None = None


class PaymentOut(BaseModel):
    id: int
    order_id: int
    amount: float
    method: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True
