import logging

from sqlalchemy import select

from . import rabbitmq
from .config import settings
from .db import SessionLocal
from .models import Item

logger = logging.getLogger(f"{settings.service_name}.events")

# Stock is only ever touched after payment has cleared — this listens for
# order.payment_confirmed (published by orders-service), never order.created directly.
ROUTING_KEYS = ["order.payment_confirmed"]


async def handle_order_payment_confirmed(body: dict) -> None:
    order_id = body["order_id"]
    items = body.get("items", [])

    async with SessionLocal() as session:
        shortages = []
        to_debit: dict[str, tuple[Item, int]] = {}

        for entry in items:
            sku, qty = entry["sku"], entry["qty"]
            row = (
                await session.execute(select(Item).where(Item.sku == sku).with_for_update())
            ).scalar_one_or_none()
            if row is None or row.quantity < qty:
                shortages.append({"sku": sku, "requested": qty, "available": row.quantity if row else 0})
            else:
                to_debit[sku] = (row, qty)

        if shortages:
            await session.rollback()
            await rabbitmq.publish("inventory.out_of_stock", {"order_id": order_id, "shortages": shortages})
            return

        for row, qty in to_debit.values():
            row.quantity -= qty
        await session.commit()

    await rabbitmq.publish("inventory.reserved", {"order_id": order_id, "items": items})


HANDLERS = {"order.payment_confirmed": handle_order_payment_confirmed}
