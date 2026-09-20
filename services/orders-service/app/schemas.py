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
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
