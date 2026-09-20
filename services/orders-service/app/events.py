import logging

from sqlalchemy import select

from . import rabbitmq
from .config import settings
from .db import SessionLocal
from .models import Order

logger = logging.getLogger(f"{settings.service_name}.events")

# The saga is strictly sequential, not fan-out/fan-in: a payment must clear before inventory
# is ever touched. inventory-service doesn't listen to order.created at all — it only reacts
# to order.payment_confirmed, which this service publishes once payment.processed comes back.
ROUTING_KEYS = ["payment.processed", "payment.failed", "inventory.reserved", "inventory.out_of_stock", "payment.refunded"]


async def _load_order(session, order_id: int) -> Order | None:
    return (await session.execute(select(Order).where(Order.id == order_id))).scalar_one_or_none()


async def handle_payment_processed(body: dict) -> None:
    async with SessionLocal() as session:
        order = await _load_order(session, body["order_id"])
        if order is None:
            return
        order.payment_status = "ok"
        order.payment_id = body.get("payment_id")
        order.status = "payment_confirmed"
        await session.commit()
        await session.refresh(order)
        logger.info("order %s payment confirmed, requesting inventory reservation", order.id)

    await rabbitmq.publish(
        "order.payment_confirmed", {"order_id": order.id, "items": order.items}
    )
    await rabbitmq.publish(
        "order.updated", {"order_id": order.id, "status": order.status, "payment_status": order.payment_status}
    )


async def handle_payment_failed(body: dict) -> None:
    async with SessionLocal() as session:
        order = await _load_order(session, body["order_id"])
        if order is None:
            return
        order.payment_status = "failed"
        order.status = "cancelled"
        await session.commit()

    await rabbitmq.publish(
        "order.updated", {"order_id": body["order_id"], "status": "cancelled", "payment_status": "failed"}
    )


async def handle_inventory_reserved(body: dict) -> None:
    async with SessionLocal() as session:
        order = await _load_order(session, body["order_id"])
        if order is None:
            return
        order.inventory_status = "ok"
        order.status = "confirmed"
        await session.commit()

    await rabbitmq.publish(
        "order.updated", {"order_id": body["order_id"], "status": "confirmed", "inventory_status": "ok"}
    )


async def handle_inventory_out_of_stock(body: dict) -> None:
    async with SessionLocal() as session:
        order = await _load_order(session, body["order_id"])
        if order is None:
            return
        order.inventory_status = "failed"
        order.status = "cancelled"
        payment_id = order.payment_id
        await session.commit()

    await rabbitmq.publish(
        "order.updated", {"order_id": body["order_id"], "status": "cancelled", "inventory_status": "failed"}
    )

    # Compensating action: the payment already cleared but stock can't cover it, so unwind it.
    if payment_id is not None:
        await rabbitmq.publish("payment.refund_requested", {"order_id": body["order_id"], "payment_id": payment_id})


async def handle_payment_refunded(body: dict) -> None:
    async with SessionLocal() as session:
        order = await _load_order(session, body["order_id"])
        if order is None:
            return
        order.payment_status = "refunded"
        await session.commit()

    await rabbitmq.publish("order.updated", {"order_id": body["order_id"], "payment_status": "refunded"})


HANDLERS = {
    "payment.processed": handle_payment_processed,
    "payment.failed": handle_payment_failed,
    "inventory.reserved": handle_inventory_reserved,
    "inventory.out_of_stock": handle_inventory_out_of_stock,
    "payment.refunded": handle_payment_refunded,
}
