import asyncio
import json
import logging
from typing import Awaitable, Callable

import aio_pika

from .config import settings

logger = logging.getLogger(f"{settings.service_name}.rabbitmq")

_connection: aio_pika.abc.AbstractRobustConnection | None = None
_exchange: aio_pika.abc.AbstractExchange | None = None


async def _open_exchange() -> aio_pika.abc.AbstractExchange:
    global _connection, _exchange
    _connection = await aio_pika.connect_robust(settings.rabbitmq_url)
    channel = await _connection.channel()
    _exchange = await channel.declare_exchange(
        settings.rabbitmq_exchange, aio_pika.ExchangeType.TOPIC, durable=True
    )
    return _exchange


async def get_exchange() -> aio_pika.abc.AbstractExchange:
    if _exchange is None:
        return await _open_exchange()
    return _exchange


async def publish(routing_key: str, body: dict) -> None:
    # aio_pika's robust connection heals the TCP layer on its own after a broker outage, but a
    # channel/exchange handle obtained before the outage can be left permanently unusable for
    # publishing (ChannelInvalidStateError) even once the connection is back. Rather than trust
    # that a cached handle is still good, retry once against a freshly opened one on any failure.
    global _connection, _exchange
    message = aio_pika.Message(
        body=json.dumps(body, default=str).encode("utf-8"),
        content_type="application/json",
        delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
    )
    for attempt in range(2):
        try:
            exchange = await get_exchange()
            await exchange.publish(message, routing_key=routing_key)
            logger.info("published %s: %s", routing_key, body)
            return
        except Exception as exc:
            _connection = None
            _exchange = None
            if attempt == 1:
                logger.error("failed to publish %s after retry: %s", routing_key, exc)
                raise
            logger.warning("publish %s failed (%s), reopening connection and retrying", routing_key, exc)


async def consume(routing_keys: list[str], handlers: dict[str, Callable[[dict], Awaitable[None]]]) -> None:
    # RabbitMQ's own boot can take tens of seconds even after its healthcheck goes green (the
    # AMQP listener comes up later than the CLI ping used for the healthcheck), and a connection
    # that gets closed during that window can leave aio_pika's robust reconnect stuck. Rather
    # than trust that internal recovery, wrap the whole connect-and-declare sequence in an
    # explicit retry loop with timeouts so a stuck attempt is abandoned and retried from scratch.
    while True:
        try:
            connection = await asyncio.wait_for(aio_pika.connect_robust(settings.rabbitmq_url), timeout=15)
            try:
                channel = await asyncio.wait_for(connection.channel(), timeout=15)
                exchange = await asyncio.wait_for(
                    channel.declare_exchange(settings.rabbitmq_exchange, aio_pika.ExchangeType.TOPIC, durable=True),
                    timeout=15,
                )
                queue = await asyncio.wait_for(
                    channel.declare_queue(f"{settings.service_name}.events", durable=True), timeout=15
                )
                for rk in routing_keys:
                    await asyncio.wait_for(queue.bind(exchange, routing_key=rk), timeout=15)

                logger.info("consuming routing keys %s", routing_keys)
                async with queue.iterator() as it:
                    async for message in it:
                        async with message.process():
                            handler = handlers.get(message.routing_key)
                            if handler is None:
                                continue
                            try:
                                body = json.loads(message.body.decode("utf-8"))
                                await handler(body)
                            except Exception:
                                logger.exception("error handling %s", message.routing_key)
            finally:
                await connection.close()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("rabbitmq consumer setup failed, retrying in 5s")
            await asyncio.sleep(5)
