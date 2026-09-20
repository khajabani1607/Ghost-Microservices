import asyncio
import json
import logging

import aio_pika

from .config import settings
from .ws_manager import manager

logger = logging.getLogger("ghost.rabbitmq")


async def relay_domain_events() -> None:
    """Binds a catch-all queue to the domain_events exchange and forwards every business
    event (order.*, payment.*, inventory.*) straight to connected dashboards, so the UI
    reflects the same choreography that's visible in the RabbitMQ management console.

    RabbitMQ's AMQP listener can come up well after its healthcheck goes green, and a
    connection dropped during that window can leave aio_pika's robust reconnect stuck. Rather
    than trust that internal recovery, the whole connect-and-declare sequence is retried from
    scratch with timeouts instead of relying on it alone."""
    while True:
        try:
            connection = await asyncio.wait_for(aio_pika.connect_robust(settings.rabbitmq_url), timeout=15)
            try:
                channel = await asyncio.wait_for(connection.channel(), timeout=15)
                exchange = await asyncio.wait_for(
                    channel.declare_exchange(settings.rabbitmq_exchange, aio_pika.ExchangeType.TOPIC, durable=True),
                    timeout=15,
                )
                queue = await asyncio.wait_for(channel.declare_queue(exclusive=True), timeout=15)
                await asyncio.wait_for(queue.bind(exchange, routing_key="#"), timeout=15)

                logger.info("relaying all domain events to websocket clients")
                async with queue.iterator() as it:
                    async for message in it:
                        async with message.process():
                            try:
                                body = json.loads(message.body.decode("utf-8"))
                            except json.JSONDecodeError:
                                continue
                            await manager.broadcast(
                                {"channel": "domain", "routing_key": message.routing_key, **body}
                            )
            finally:
                await connection.close()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("rabbitmq relay setup failed, retrying in 5s")
            await asyncio.sleep(5)
