from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import ServiceDependency, ServiceRegistry


async def compute_blast_radius(session: AsyncSession, failed_service: str) -> list[str]:
    """Every service that transitively depends on `failed_service` — i.e. what breaks next."""
    deps = (await session.execute(select(ServiceDependency))).scalars().all()
    names = {s.id: s.name for s in (await session.execute(select(ServiceRegistry))).scalars()}

    reverse: dict[str, list[str]] = defaultdict(list)
    for dep in deps:
        dependent_name = names.get(dep.service_id)
        dependency_name = names.get(dep.depends_on_id)
        if dependent_name and dependency_name:
            reverse[dependency_name].append(dependent_name)

    visited: set[str] = set()
    queue: deque[str] = deque(reverse.get(failed_service, []))
    while queue:
        node = queue.popleft()
        if node in visited:
            continue
        visited.add(node)
        queue.extend(reverse.get(node, []))
    return sorted(visited)
