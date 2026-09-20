import asyncio
import json
import logging
import time
from collections import defaultdict, deque

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from .config import settings
from .percentile import percentile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ghost.consumer")

_windows: dict[str, deque] = defaultdict(lambda: deque(maxlen=settings.latency_window_size))
_drifting: dict[str, bool] = defaultdict(bool)


async def run() -> None:
    consumer = AIOKafkaConsumer(
        settings.kafka_topic_heartbeats,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id="ghost-consumer-p95",
        value_deserializer=lambda v: json.loads(v.decode("utf-8")),
        auto_offset_reset="latest",
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )

    await consumer.start()
    await producer.start()
    logger.info("ghost-consumer watching '%s' for rolling p95 latency", settings.kafka_topic_heartbeats)

    try:
        async for msg in consumer:
            service = msg.value.get("service_name")
            latency = msg.value.get("latency_ms", 0.0)
            if not service:
                continue

            window = _windows[service]
            window.append(latency)
            p95 = percentile(list(window), 95)

            was_drifting = _drifting[service]
            is_drifting = p95 > settings.latency_p95_threshold_ms and len(window) >= 5

            if is_drifting and not was_drifting:
                _drifting[service] = True
                await producer.send_and_wait(
                    settings.kafka_topic_latency_alerts,
                    {
                        "event": "latency_drift_start",
                        "service_name": service,
                        "p95_ms": round(p95, 1),
                        "threshold_ms": settings.latency_p95_threshold_ms,
                        "ts": time.time(),
                    },
                )
                logger.warning("latency drift START on %s: p95=%.1fms", service, p95)
            elif not is_drifting and was_drifting:
                _drifting[service] = False
                await producer.send_and_wait(
                    settings.kafka_topic_latency_alerts,
                    {
                        "event": "latency_drift_resolved",
                        "service_name": service,
                        "p95_ms": round(p95, 1),
                        "threshold_ms": settings.latency_p95_threshold_ms,
                        "ts": time.time(),
                    },
                )
                logger.info("latency drift RESOLVED on %s: p95=%.1fms", service, p95)
    finally:
        await consumer.stop()
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(run())
