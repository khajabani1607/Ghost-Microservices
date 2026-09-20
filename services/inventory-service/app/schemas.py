from datetime import datetime

from pydantic import BaseModel


class ItemCreate(BaseModel):
    sku: str
    name: str
    quantity: int
    price: float


class ItemUpdate(BaseModel):
    name: str | None = None
    quantity: int | None = None
    price: float | None = None


class ItemOut(BaseModel):
    id: int
    sku: str
    name: str
    quantity: int
    price: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
