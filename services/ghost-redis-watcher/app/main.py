import asyncio
import json
import logging
import time

import redis.asyncio as redis
from aiokafka import AIOKafkaProducer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from . import graph
from .config import settings
from .models import Base, Incident, ServiceRegistry, engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ghost.redis-watcher")

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def ensure_schema() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def handle_expired_key(key: str, producer: AIOKafkaProducer) -> None:
    if not key.startswith("heartbeat:"):
        return
    service_name = key.split(":", 1)[1]

    async with SessionLocal() as session:
        service = (
            await session.execute(select(ServiceRegistry).where(ServiceRegistry.name == service_name))
        ).scalar_one_or_none()
        if service is None:
            logger.warning("heartbeat expired for unregistered service %s", service_name)
            return

        already_open = (
            await session.execute(
                select(Incident).where(
                    Incident.service_name == service_name,
                    Incident.kind == "heartbeat_missed",
                    Incident.status == "open",
                )
            )
        ).scalar_one_or_none()
        if already_open is not None:
            return

        blast_radius = await graph.compute_blast_radius(session, service_name)

        incident = Incident(
            service_id=service.id,
            service_name=service_name,
            kind="heartbeat_missed",
            status="open",
            blast_radius=blast_radius,
            detail="heartbeat TTL expired in Redis — service stopped reporting in",
        )
        session.add(incident)
        await session.commit()
        await session.refresh(incident)

        logger.warning(
            "INCIDENT %s down — blast radius: %s", service_name, blast_radius or "(none)"
        )

        await producer.send_and_wait(
            settings.kafka_topic_incidents,
            {
                "event": "incident_opened",
                "incident_id": incident.id,
                "service_name": service_name,
                "kind": "heartbeat_missed",
                "blast_radius": blast_radius,
                "ts": time.time(),
            },
        )


async def run() -> None:
    await ensure_schema()

    redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    pubsub = redis_client.pubsub()
    await pubsub.psubscribe(settings.expired_channel)

    producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    await producer.start()

    logger.info("ghost-redis-watcher listening on %s", settings.expired_channel)

    try:
        async for message in pubsub.listen():
            if message["type"] != "pmessage":
                continue
            key = message["data"]
            try:
                await handle_expired_key(key, producer)
            except Exception:
                logger.exception("failed handling expired key %s", key)
    finally:
        await producer.stop()
        await pubsub.close()


if __name__ == "__main__":
    asyncio.run(run())
