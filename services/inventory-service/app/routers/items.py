from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..models import Item
from ..schemas import ItemCreate, ItemOut, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.post("", response_model=ItemOut, status_code=201)
async def create_item(payload: ItemCreate, session: AsyncSession = Depends(get_session)):
    existing = (await session.execute(select(Item).where(Item.sku == payload.sku))).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(409, f"sku {payload.sku} already exists")
    item = Item(**payload.model_dump())
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


@router.get("", response_model=list[ItemOut])
async def list_items(session: AsyncSession = Depends(get_session)):
    items = (await session.execute(select(Item).order_by(Item.sku))).scalars().all()
    return items


@router.get("/{item_id}", response_model=ItemOut)
async def get_item(item_id: int, session: AsyncSession = Depends(get_session)):
    item = await session.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "item not found")
    return item


@router.patch("/{item_id}", response_model=ItemOut)
async def update_item(item_id: int, payload: ItemUpdate, session: AsyncSession = Depends(get_session)):
    item = await session.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "item not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    await session.commit()
    await session.refresh(item)
    return item


@router.delete("/{item_id}", status_code=204)
async def delete_item(item_id: int, session: AsyncSession = Depends(get_session)):
    item = await session.get(Item, item_id)
    if item is None:
        raise HTTPException(404, "item not found")
    await session.delete(item)
    await session.commit()
