from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import rabbitmq
from ..db import get_session
from ..models import Order
from ..schemas import OrderCreate, OrderOut, OrderUpdate

router = APIRouter(prefix="/orders", tags=["orders"])


def _total(items: list[dict]) -> float:
    return round(sum(item["qty"] * item["price"] for item in items), 2)


@router.post("", response_model=OrderOut, status_code=201)
async def create_order(payload: OrderCreate, session: AsyncSession = Depends(get_session)):
    items = [item.model_dump() for item in payload.items]
    order = Order(
        customer_name=payload.customer_name,
        items=items,
        total_amount=_total(items),
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)

    await rabbitmq.publish(
        "order.created",
        {
            "order_id": order.id,
            "customer_name": order.customer_name,
            "items": items,
            "total_amount": order.total_amount,
        },
    )
    return order


@router.get("", response_model=list[OrderOut])
async def list_orders(session: AsyncSession = Depends(get_session)):
    orders = (await session.execute(select(Order).order_by(Order.created_at.desc()))).scalars().all()
    return orders


@router.get("/{order_id}", response_model=OrderOut)
async def get_order(order_id: int, session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "order not found")
    return order


@router.patch("/{order_id}", response_model=OrderOut)
async def update_order(order_id: int, payload: OrderUpdate, session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "order not found")
    if order.status != "pending":
        raise HTTPException(409, "only pending orders can be edited")

    if payload.customer_name is not None:
        order.customer_name = payload.customer_name
    if payload.items is not None:
        items = [item.model_dump() for item in payload.items]
        order.items = items
        order.total_amount = _total(items)

    await session.commit()
    await session.refresh(order)
    await rabbitmq.publish("order.updated", {"order_id": order.id, "status": order.status})
    return order


@router.post("/{order_id}/cancel", response_model=OrderOut)
async def cancel_order(order_id: int, session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "order not found")
    order.status = "cancelled"
    await session.commit()
    await session.refresh(order)
    await rabbitmq.publish("order.cancelled", {"order_id": order.id})
    return order


@router.delete("/{order_id}", status_code=204)
async def delete_order(order_id: int, session: AsyncSession = Depends(get_session)):
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(404, "order not found")
    await session.delete(order)
    await session.commit()
