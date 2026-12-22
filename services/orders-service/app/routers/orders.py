from fastapi import APIRouter, HTTPException

from .. import rabbitmq
from ..db import apply_change, next_order_id, orders, utcnow
from ..schemas import OrderCreate, OrderOut, OrderUpdate

router = APIRouter(prefix="/orders", tags=["orders"])


def _total(items: list[dict]) -> float:
    return round(sum(item["qty"] * item["price"] for item in items), 2)


async def _get_or_404(order_id: int) -> dict:
    order = await orders.find_one({"_id": order_id})
    if order is None:
        raise HTTPException(404, "order not found")
    return order


@router.post("", response_model=OrderOut, status_code=201)
async def create_order(payload: OrderCreate):
    items = [item.model_dump() for item in payload.items]
    now = utcnow()
    order = {
        "_id": await next_order_id(),
        "customer_name": payload.customer_name,
        "items": items,  # nested directly in the order document — no separate table, no join
        "total_amount": _total(items),
        "status": "pending",
        "payment_status": "pending",
        "inventory_status": "pending",
        "payment_id": None,
        "status_history": [{"event": "order.created", "changes": {"status": "pending"}, "at": now}],
        "created_at": now,
        "updated_at": now,
    }
    await orders.insert_one(order)

    await rabbitmq.publish(
        "order.created",
        {
            "order_id": order["_id"],
            "customer_name": order["customer_name"],
            "items": items,
            "total_amount": order["total_amount"],
        },
    )
    return OrderOut.from_doc(order)


@router.get("", response_model=list[OrderOut])
async def list_orders():
    docs = await orders.find().sort("created_at", -1).to_list(length=None)
    return [OrderOut.from_doc(d) for d in docs]


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(order_id: int):
    return OrderOut.from_doc(await _get_or_404(order_id))


@router.patch("/{order_id}", response_model=OrderOut)
async def update_order(order_id: int, payload: OrderUpdate):
    changes: dict = {}
    if payload.customer_name is not None:
        changes["customer_name"] = payload.customer_name
    if payload.items is not None:
        items = [item.model_dump() for item in payload.items]
        changes["items"] = items
        changes["total_amount"] = _total(items)

    if not changes:
        return OrderOut.from_doc(await _get_or_404(order_id))

    # The "only pending orders can be edited" rule is part of the match itself, so the check and
    # the write happen as one atomic operation — a payment confirmation landing between them can't
    # slip through the way a separate read-then-write could.
    order = await apply_change(order_id, "order.edited", changes, only_if={"status": "pending"})
    if order is None:
        await _get_or_404(order_id)  # raises 404 if it doesn't exist at all
        raise HTTPException(409, "only pending orders can be edited")

    await rabbitmq.publish("order.updated", {"order_id": order["_id"], "status": order["status"]})
    return OrderOut.from_doc(order)


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(order_id: int):
    order = await apply_change(order_id, "order.cancelled", {"status": "cancelled"})
    if order is None:
        raise HTTPException(404, "order not found")
    await rabbitmq.publish("order.cancelled", {"order_id": order["_id"]})
    return OrderOut.from_doc(order)


@router.delete("/{order_id}", status_code=204)
async def delete_order(order_id: int):
    result = await orders.delete_one({"_id": order_id})
    if result.deleted_count == 0:
        raise HTTPException(404, "order not found")
