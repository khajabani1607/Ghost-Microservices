import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import kafka_bus, rabbitmq_bus
from .db import ensure_schema
from .routers import chaos, heartbeats, incidents, services, ws

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ghost.api")

_background_tasks: list[asyncio.Task] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_schema()
    await kafka_bus.start_producer()

    _background_tasks.append(asyncio.create_task(kafka_bus.consume_incidents()))
    _background_tasks.append(asyncio.create_task(kafka_bus.consume_latency_alerts()))
    _background_tasks.append(asyncio.create_task(rabbitmq_bus.relay_domain_events()))

    logger.info("ghost-api ready")
    yield

    for task in _background_tasks:
        task.cancel()
    await asyncio.gather(*_background_tasks, return_exceptions=True)
    await kafka_bus.stop_producer()


app = FastAPI(title="Ghost", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(services.router)
app.include_router(heartbeats.router)
app.include_router(incidents.router)
app.include_router(chaos.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
