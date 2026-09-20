from datetime import date

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncSession:
    async with SessionLocal() as session:
        yield session


# heartbeat_log is a high-volume, append-only time series, so it's declarative-partitioned by
# month rather than being one ever-growing table. SQLAlchemy's ORM can't express PARTITION BY
# directly, so the DDL is raw SQL run once at startup and is idempotent.
_CREATE_PARENT = """
CREATE TABLE IF NOT EXISTS heartbeat_log (
    id BIGSERIAL,
    service_name TEXT NOT NULL,
    latency_ms DOUBLE PRECISION,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);
"""

_CREATE_INDEX = """
CREATE INDEX IF NOT EXISTS ix_heartbeat_log_service_time
    ON heartbeat_log (service_name, created_at DESC);
"""


def _month_bounds(offset: int) -> tuple[date, date]:
    today = date.today()
    month = today.month - 1 + offset
    year = today.year + month // 12
    month = month % 12 + 1
    start = date(year, month, 1)
    end_month = month % 12 + 1
    end_year = year + (1 if month == 12 else 0)
    end = date(end_year, end_month, 1)
    return start, end


async def ensure_schema() -> None:
    async with engine.begin() as conn:
        # ORM-mapped tables: services, service_dependencies, incidents
        from . import models  # noqa: F401  (registers mappers on Base)

        await conn.run_sync(Base.metadata.create_all)

        await conn.execute(text(_CREATE_PARENT))
        await conn.execute(text(_CREATE_INDEX))

        # Keep a rolling window: last month through two months ahead. asyncpg's DDL path
        # doesn't accept bind parameters (only SELECT/INSERT/UPDATE/DELETE do), so the dates —
        # computed internally, never from user input — are inlined as literals.
        for offset in range(-1, 3):
            start, end = _month_bounds(offset)
            partition_name = f"heartbeat_log_{start.strftime('%Y_%m')}"
            await conn.execute(
                text(
                    f"CREATE TABLE IF NOT EXISTS {partition_name} "
                    f"PARTITION OF heartbeat_log FOR VALUES FROM ('{start.isoformat()}') TO ('{end.isoformat()}')"
                )
            )
