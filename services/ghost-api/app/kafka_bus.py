import json
import logging
import time

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from .config import settings
from .ws_manager import manager

logger = logging.getLogger("ghost.kafka")

_producer: AIOKafkaProducer | None = None


async def start_producer() -> None:
    global _producer
    _producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    await _producer.start()


async def stop_producer() -> None:
    if _producer:
        await _producer.stop()


async def publish_heartbeat_event(service_name: str, latency_ms: float) -> None:
    if not _producer:
        return
    await _producer.send_and_wait(
        settings.kafka_topic_heartbeats,
        {"service_name": service_name, "latency_ms": latency_ms, "ts": time.time()},
    )


async def _consume(topic: str, channel: str) -> None:
    consumer = AIOKafkaConsumer(
        topic,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id="ghost-api-relay",
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="latest",
    )
    await consumer.start()
    try:
        async for msg in consumer:
            await manager.broadcast({"channel": channel, **msg.value})
    finally:
        await consumer.stop()


async def consume_incidents() -> None:
    await _consume(settings.kafka_topic_incidents, "incident")


async def consume_latency_alerts() -> None:
    await _consume(settings.kafka_topic_latency_alerts, "latency_alert")
