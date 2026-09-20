import logging

from . import rabbitmq
from .config import settings
from .db import SessionLocal
from .models import Payment

logger = logging.getLogger(f"{settings.service_name}.events")

ROUTING_KEYS = ["order.created", "payment.refund_requested"]


async def handle_order_created(body: dict) -> None:
    """Opens a payment for the order but does NOT resolve it — a human has to hit
    Approve/Reject in the dashboard. Nothing downstream (order confirmation, inventory
    reservation) happens until that approval comes back as payment.processed."""
    order_id = body["order_id"]
    amount = body.get("total_amount", 0.0)

    async with SessionLocal() as session:
        payment = Payment(order_id=order_id, amount=amount, status="pending_approval")
        session.add(payment)
        await session.commit()
        await session.refresh(payment)

    logger.info("payment %s for order %s awaiting manual approval", payment.id, order_id)
    await rabbitmq.publish(
        "payment.awaiting_approval",
        {"order_id": order_id, "payment_id": payment.id, "amount": amount},
    )


async def handle_refund_requested(body: dict) -> None:
    payment_id = body["payment_id"]
    order_id = body["order_id"]

    async with SessionLocal() as session:
        payment = await session.get(Payment, payment_id)
        if payment is None:
            return
        payment.status = "refunded"
        await session.commit()

    await rabbitmq.publish("payment.refunded", {"order_id": order_id, "payment_id": payment_id})
    logger.info("refunded payment %s for order %s (inventory couldn't cover it)", payment_id, order_id)


HANDLERS = {
    "order.created": handle_order_created,
    "payment.refund_requested": handle_refund_requested,
}
