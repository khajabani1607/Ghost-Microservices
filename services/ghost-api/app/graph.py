from collections import defaultdict, deque

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import ServiceDependency, ServiceRegistry


async def load_edges(session: AsyncSession) -> list[tuple[str, str]]:
    """Returns (dependent, dependency) name pairs, e.g. ('orders-service', 'payment-service')."""
    edges: list[tuple[str, str]] = []
    deps = (await session.execute(select(ServiceDependency))).scalars().all()
    names = {s.id: s.name for s in (await session.execute(select(ServiceRegistry))).scalars()}
    for dep in deps:
        dependent_name = names.get(dep.service_id)
        dependency_name = names.get(dep.depends_on_id)
        if dependent_name and dependency_name:
            edges.append((dependent_name, dependency_name))
    return edges


async def compute_blast_radius(session: AsyncSession, failed_service: str) -> list[str]:
    """Every service that transitively depends on `failed_service` — i.e. what breaks next."""
    edges = await load_edges(session)
    # reverse adjacency: dependency -> [dependents]
    reverse: dict[str, list[str]] = defaultdict(list)
    for dependent, dependency in edges:
        reverse[dependency].append(dependent)

    visited: set[str] = set()
    queue: deque[str] = deque(reverse.get(failed_service, []))
    while queue:
        node = queue.popleft()
        if node in visited:
            continue
        visited.add(node)
        queue.extend(reverse.get(node, []))
    return sorted(visited)
