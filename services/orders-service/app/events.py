import logging

from . import rabbitmq
from .config import settings
from .db import apply_change

logger = logging.getLogger(f"{settings.service_name}.events")

# The saga is strictly sequential, not fan-out/fan-in: a payment must clear before inventory
# is ever touched. inventory-service doesn't listen to order.created at all — it only reacts
# to order.payment_confirmed, which this service publishes once payment.processed comes back.
ROUTING_KEYS = ["payment.processed", "payment.failed", "inventory.reserved", "inventory.out_of_stock", "payment.refunded"]

# Each handler is a single atomic Mongo update (apply_change): it sets the order's new state and
# appends the step to the order's status_history together, so the dashboard can show exactly when
# each saga step happened. Returns None (and the handler stops) if the order no longer exists.


async def handle_payment_processed(body: dict) -> None:
    order = await apply_change(
        body["order_id"],
        "payment.processed",
        {"payment_status": "ok", "payment_id": body.get("payment_id"), "status": "payment_confirmed"},
    )
    if order is None:
        return
    logger.info("order %s payment confirmed, requesting inventory reservation", order["_id"])

    await rabbitmq.publish(
        "order.payment_confirmed", {"order_id": order["_id"], "items": order["items"]}
    )
    await rabbitmq.publish(
        "order.updated",
        {"order_id": order["_id"], "status": order["status"], "payment_status": order["payment_status"]},
    )


async def handle_payment_failed(body: dict) -> None:
    order = await apply_change(
        body["order_id"], "payment.failed", {"payment_status": "failed", "status": "cancelled"}
    )
    if order is None:
        return

    await rabbitmq.publish(
        "order.updated", {"order_id": body["order_id"], "status": "cancelled", "payment_status": "failed"}
    )


async def handle_inventory_reserved(body: dict) -> None:
    order = await apply_change(
        body["order_id"], "inventory.reserved", {"inventory_status": "ok", "status": "confirmed"}
    )
    if order is None:
        return

    await rabbitmq.publish(
        "order.updated", {"order_id": body["order_id"], "status": "confirmed", "inventory_status": "ok"}
    )


async def handle_inventory_out_of_stock(body: dict) -> None:
    order = await apply_change(
        body["order_id"], "inventory.out_of_stock", {"inventory_status": "failed", "status": "cancelled"}
    )
    if order is None:
        return

    await rabbitmq.publish(
        "order.updated", {"order_id": body["order_id"], "status": "cancelled", "inventory_status": "failed"}
    )

    # Compensating action: the payment already cleared but stock can't cover it, so unwind it.
    payment_id = order.get("payment_id")
    if payment_id is not None:
        await rabbitmq.publish("payment.refund_requested", {"order_id": body["order_id"], "payment_id": payment_id})


async def handle_payment_refunded(body: dict) -> None:
    order = await apply_change(body["order_id"], "payment.refunded", {"payment_status": "refunded"})
    if order is None:
        return

    await rabbitmq.publish("order.updated", {"order_id": body["order_id"], "payment_status": "refunded"})


HANDLERS = {
    "payment.processed": handle_payment_processed,
    "payment.failed": handle_payment_failed,
    "inventory.reserved": handle_inventory_reserved,
    "inventory.out_of_stock": handle_inventory_out_of_stock,
    "payment.refunded": handle_payment_refunded,
}
