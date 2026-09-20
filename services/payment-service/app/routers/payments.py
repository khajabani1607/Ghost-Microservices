from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import rabbitmq
from ..db import get_session
from ..models import Payment
from ..schemas import PaymentCreate, PaymentOut, PaymentUpdate

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentOut, status_code=201)
async def create_payment(payload: PaymentCreate, session: AsyncSession = Depends(get_session)):
    # manual/test payments settle immediately, but still flow through the same event as
    # payments created by the order.created choreography — keeps the two paths consistent.
    payment = Payment(order_id=payload.order_id, amount=payload.amount, method=payload.method, status="succeeded")
    session.add(payment)
    await session.commit()
    await session.refresh(payment)

    await rabbitmq.publish(
        "payment.processed",
        {"order_id": payment.order_id, "payment_id": payment.id, "amount": payment.amount, "status": "succeeded"},
    )
    return payment


@router.post("/{payment_id}/approve", response_model=PaymentOut)
async def approve_payment(payment_id: int, session: AsyncSession = Depends(get_session)):
    """The manual gate in the order saga: nothing downstream (order confirmation, inventory
    reservation) happens until a human approves the payment here."""
    payment = await session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    if payment.status != "pending_approval":
        raise HTTPException(409, f"payment is '{payment.status}', not awaiting approval")

    payment.status = "succeeded"
    await session.commit()
    await session.refresh(payment)

    await rabbitmq.publish(
        "payment.processed",
        {"order_id": payment.order_id, "payment_id": payment.id, "amount": payment.amount, "status": "succeeded"},
    )
    return payment


@router.post("/{payment_id}/reject", response_model=PaymentOut)
async def reject_payment(payment_id: int, session: AsyncSession = Depends(get_session)):
    payment = await session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    if payment.status != "pending_approval":
        raise HTTPException(409, f"payment is '{payment.status}', not awaiting approval")

    payment.status = "failed"
    await session.commit()
    await session.refresh(payment)

    await rabbitmq.publish(
        "payment.failed",
        {"order_id": payment.order_id, "payment_id": payment.id, "reason": "rejected by reviewer"},
    )
    return payment


@router.post("/{payment_id}/refund", response_model=PaymentOut)
async def refund_payment(payment_id: int, session: AsyncSession = Depends(get_session)):
    payment = await session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    if payment.status != "succeeded":
        raise HTTPException(409, f"payment is '{payment.status}', only a succeeded payment can be refunded")

    payment.status = "refunded"
    await session.commit()
    await session.refresh(payment)

    await rabbitmq.publish("payment.refunded", {"order_id": payment.order_id, "payment_id": payment.id})
    return payment


@router.get("", response_model=list[PaymentOut])
async def list_payments(session: AsyncSession = Depends(get_session)):
    payments = (await session.execute(select(Payment).order_by(Payment.created_at.desc()))).scalars().all()
    return payments


@router.get("/{payment_id}", response_model=PaymentOut)
async def get_payment(payment_id: int, session: AsyncSession = Depends(get_session)):
    payment = await session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    return payment


@router.patch("/{payment_id}", response_model=PaymentOut)
async def update_payment(payment_id: int, payload: PaymentUpdate, session: AsyncSession = Depends(get_session)):
    payment = await session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    if payload.method is not None:
        payment.method = payload.method
    await session.commit()
    await session.refresh(payment)
    return payment


@router.delete("/{payment_id}", status_code=204)
async def delete_payment(payment_id: int, session: AsyncSession = Depends(get_session)):
    payment = await session.get(Payment, payment_id)
    if payment is None:
        raise HTTPException(404, "payment not found")
    await session.delete(payment)
    await session.commit()
