from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db import get_session
from ..models import Incident
from ..schemas import IncidentOut

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
async def list_incidents(
    status: str | None = Query(default=None, description="open | resolved"),
    session: AsyncSession = Depends(get_session),
):
    stmt = select(Incident).order_by(Incident.started_at.desc()).limit(100)
    if status:
        stmt = stmt.where(Incident.status == status)
    incidents = (await session.execute(stmt)).scalars().all()
    return incidents
