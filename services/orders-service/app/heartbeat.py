import asyncio
import logging
import time

import httpx
from sqlalchemy import text

from .config import settings
from .db import engine

logger = logging.getLogger(f"{settings.service_name}.heartbeat")


async def register() -> None:
    async with httpx.AsyncClient(timeout=5) as client:
        for _ in range(30):
            try:
                await client.post(
                    f"{settings.ghost_api_url}/services/register",
                    json={"name": settings.service_name, "dependencies": settings.depends_on_list},
                )
                logger.info("registered with ghost-api (depends on: %s)", settings.depends_on_list)
                return
            except httpx.HTTPError:
                await asyncio.sleep(2)
        logger.error("could not register with ghost-api after retries")


async def _db_ping_latency_ms() -> float:
    start = time.perf_counter()
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))
    return (time.perf_counter() - start) * 1000


async def run_heartbeat_loop() -> None:
    await register()
    async with httpx.AsyncClient(timeout=5) as client:
        while True:
            try:
                latency_ms = await _db_ping_latency_ms()
                await client.post(
                    f"{settings.ghost_api_url}/heartbeats",
                    json={"service_name": settings.service_name, "latency_ms": latency_ms},
                )
            except Exception as exc:
                logger.warning("heartbeat failed: %s", exc)
            await asyncio.sleep(settings.heartbeat_interval_seconds)
