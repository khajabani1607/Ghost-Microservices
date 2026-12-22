import asyncio
import logging
import random

import docker
from docker.errors import DockerException

from .config import settings

logger = logging.getLogger("ghost.chaos")

_client: docker.DockerClient | None = None

# Infra targets are container names, not compose service names — stopping them is a real
# docker stop/start, not a mocked error. Every service sharing that container genuinely
# fails for the outage window; there's nothing simulated about the failure it produces.
INFRA_CONTAINERS = {
    "postgres": "ghost-postgres",
    "mongo": "ghost-mongo",
    "rabbitmq": "ghost-rabbitmq",
    "redis": "ghost-redis",
    "kafka": "ghost-kafka",
}


def _get_client() -> docker.DockerClient:
    global _client
    if _client is None:
        _client = docker.DockerClient(base_url=f"unix://{settings.docker_socket}")
    return _client


async def _stop_and_recover(container_name: str, recovery_seconds: int) -> None:
    loop = asyncio.get_running_loop()

    def _stop() -> None:
        client = _get_client()
        client.containers.get(container_name).stop(timeout=1)

    try:
        await loop.run_in_executor(None, _stop)
    except DockerException as exc:
        logger.error("chaos: failed to stop %s: %s", container_name, exc)
        raise

    asyncio.create_task(_recover(container_name, recovery_seconds))


async def _recover(container_name: str, recovery_seconds: int) -> None:
    await asyncio.sleep(recovery_seconds)
    loop = asyncio.get_running_loop()

    def _start() -> None:
        client = _get_client()
        client.containers.get(container_name).start()

    try:
        await loop.run_in_executor(None, _start)
    except DockerException as exc:
        logger.error("chaos: failed to restart %s: %s", container_name, exc)


async def trigger_chaos() -> str:
    """Stops a random demo business service's container. It comes back on its own after
    CHAOS_RECOVERY_SECONDS, which is what lets the dashboard show both the outage
    and the recovery without anyone touching a terminal."""
    target = random.choice(settings.chaos_target_list)
    await _stop_and_recover(target, settings.chaos_recovery_seconds)
    return target


async def trigger_infra_chaos(name: str, recovery_seconds: int) -> str:
    """Stops a real shared infrastructure container (Postgres/RabbitMQ/Redis/Kafka) so every
    service depending on it hits a genuine connection failure for the outage window."""
    container_name = INFRA_CONTAINERS.get(name)
    if container_name is None:
        raise ValueError(f"unknown infra target '{name}', expected one of {list(INFRA_CONTAINERS)}")
    await _stop_and_recover(container_name, recovery_seconds)
    return container_name
