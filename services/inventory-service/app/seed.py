from sqlalchemy import select

from .db import SessionLocal
from .models import Item

_DEMO_ITEMS = [
    {"sku": "SKU-001", "name": "Widget", "quantity": 100, "price": 9.99},
    {"sku": "SKU-002", "name": "Gadget", "quantity": 50, "price": 19.99},
    {"sku": "SKU-003", "name": "Gizmo", "quantity": 200, "price": 4.99},
]


async def seed_demo_items() -> None:
    async with SessionLocal() as session:
        existing = (await session.execute(select(Item))).scalars().first()
        if existing is not None:
            return
        session.add_all(Item(**data) for data in _DEMO_ITEMS)
        await session.commit()
