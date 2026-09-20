import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import rabbitmq
from .config import settings
from .db import ensure_schema
from .events import HANDLERS, ROUTING_KEYS
from .heartbeat import run_heartbeat_loop
from .routers import items
from .seed import seed_demo_items

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(settings.service_name)

_tasks: list[asyncio.Task] = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ensure_schema()
    await seed_demo_items()
    _tasks.append(asyncio.create_task(run_heartbeat_loop()))
    _tasks.append(asyncio.create_task(rabbitmq.consume(ROUTING_KEYS, HANDLERS)))
    logger.info("%s ready", settings.service_name)
    yield
    for task in _tasks:
        task.cancel()
    await asyncio.gather(*_tasks, return_exceptions=True)


app = FastAPI(title=settings.service_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(items.router)


@app.get("/health")
async def health():
    return {"status": "ok"}
