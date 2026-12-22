"""MongoDB access for orders-service.

An order is stored as one document: its line items are nested inside it, and every saga step
appends to its `status_history` array, so a single read returns the order's whole timeline.

`_id` is a plain integer rather than an ObjectId. Order ids travel inside RabbitMQ events and
payment-service stores them in an integer column, so keeping them integers means no other
service has to change. They come from an atomic counter document (see `next_order_id`).
"""

from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING, DESCENDING, ReturnDocument

from .config import settings

# tz_aware=True: hand back timezone-aware datetimes, so API timestamps carry "+00:00" the same
# way they did when orders lived in Postgres (TIMESTAMPTZ).
# serverSelectionTimeoutMS=5000: if Mongo is down (e.g. stopped by the chaos panel), fail a
# request after 5s instead of the driver's default 30s, so outages surface quickly.
client = AsyncIOMotorClient(settings.mongo_url, tz_aware=True, serverSelectionTimeoutMS=5000)
db = client[settings.mongo_db]
orders = db["orders"]
counters = db["counters"]


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def ensure_indexes() -> None:
    """Idempotent: create_index is a no-op when the index already exists."""
    await orders.create_index([("created_at", DESCENDING)])
    await orders.create_index([("status", ASCENDING)])


async def next_order_id() -> int:
    """Atomically increments and returns the order sequence.

    find_one_and_update is a single atomic operation on the server, so two orders created at
    the same moment can never be handed the same id. upsert=True creates the counter on first use.
    """
    counter = await counters.find_one_and_update(
        {"_id": "order_id"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return counter["seq"]


async def apply_change(
    order_id: int, event: str, changes: dict, only_if: dict | None = None
) -> dict | None:
    """Applies one state change to an order and records it in its timeline, atomically.

    `$set` writes the new field values and `$push` appends a history entry in the same update,
    so the stored state and the timeline can never disagree. `only_if` adds extra conditions to
    the match (e.g. {"status": "pending"}), turning a read-check-write into one atomic step.

    Returns the updated document, or None if no order matched.
    """
    now = utcnow()
    return await orders.find_one_and_update(
        {"_id": order_id, **(only_if or {})},
        {
            "$set": {**changes, "updated_at": now},
            "$push": {"status_history": {"event": event, "changes": changes, "at": now}},
        },
        return_document=ReturnDocument.AFTER,
    )


async def ping() -> None:
    await db.command("ping")
