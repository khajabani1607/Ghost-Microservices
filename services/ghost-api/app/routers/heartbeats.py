from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from .. import kafka_bus
from ..db import get_session
from ..models import Incident, ServiceRegistry
from ..redis_client import mark_alive
from ..schemas import HeartbeatAck, HeartbeatIn
from ..ws_manager import manager

router = APIRouter(prefix="/heartbeats", tags=["heartbeats"])


@router.post("", response_model=HeartbeatAck)
async def ingest_heartbeat(payload: HeartbeatIn, session: AsyncSession = Depends(get_session)):
    service = (
        await session.execute(select(ServiceRegistry).where(ServiceRegistry.name == payload.service_name))
    ).scalar_one_or_none()
    if service is None:
        # A heartbeat from a service that hasn't called /services/register yet still counts —
        # register it bare so a slow startup order never causes a false "down" alert.
        service = ServiceRegistry(name=payload.service_name)
        session.add(service)
        await session.flush()

    await mark_alive(payload.service_name)

    await session.execute(
        text("INSERT INTO heartbeat_log (service_name, latency_ms, created_at) VALUES (:name, :latency, :ts)"),
        {"name": payload.service_name, "latency": payload.latency_ms, "ts": datetime.now(timezone.utc)},
    )

    open_incident = (
        await session.execute(
            select(Incident).where(
                Incident.service_name == payload.service_name,
                Incident.kind == "heartbeat_missed",
                Incident.status == "open",
            )
        )
    ).scalar_one_or_none()
    if open_incident is not None:
        open_incident.status = "resolved"
        open_incident.resolved_at = datetime.now(timezone.utc)
        await manager.broadcast(
            {
                "channel": "ghost",
                "event": "recovered",
                "service_name": payload.service_name,
                "incident_id": open_incident.id,
            }
        )

    await session.commit()
    await kafka_bus.publish_heartbeat_event(payload.service_name, payload.latency_ms)

    return HeartbeatAck(status="ok", service_name=payload.service_name)
