from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .. import graph
from ..db import get_session
from ..models import ServiceDependency, ServiceRegistry
from ..redis_client import is_alive
from ..schemas import GraphEdge, GraphNode, GraphOut, ServiceOut, ServiceRegisterIn

router = APIRouter(prefix="/services", tags=["services"])


@router.post("/register", response_model=ServiceOut)
async def register_service(payload: ServiceRegisterIn, session: AsyncSession = Depends(get_session)):
    service = (
        await session.execute(select(ServiceRegistry).where(ServiceRegistry.name == payload.name))
    ).scalar_one_or_none()

    if service is None:
        service = ServiceRegistry(name=payload.name, description=payload.description)
        session.add(service)
        await session.flush()
    elif payload.description:
        service.description = payload.description

    if payload.dependencies:
        existing = (
            await session.execute(
                select(ServiceRegistry).where(ServiceRegistry.name.in_(payload.dependencies))
            )
        ).scalars().all()
        by_name = {s.name: s for s in existing}
        for dep_name in payload.dependencies:
            dep_service = by_name.get(dep_name)
            if dep_service is None:
                dep_service = ServiceRegistry(name=dep_name)
                session.add(dep_service)
                await session.flush()
                by_name[dep_name] = dep_service

            already = (
                await session.execute(
                    select(ServiceDependency).where(
                        ServiceDependency.service_id == service.id,
                        ServiceDependency.depends_on_id == dep_service.id,
                    )
                )
            ).scalar_one_or_none()
            if already is None:
                session.add(ServiceDependency(service_id=service.id, depends_on_id=dep_service.id))

    await session.commit()
    return await _to_service_out(session, service)


@router.get("", response_model=list[ServiceOut])
async def list_services(session: AsyncSession = Depends(get_session)):
    services = (await session.execute(select(ServiceRegistry))).scalars().all()
    return [await _to_service_out(session, s) for s in services]


@router.get("/graph", response_model=GraphOut)
async def get_graph(session: AsyncSession = Depends(get_session)):
    services = (await session.execute(select(ServiceRegistry))).scalars().all()
    edges = await graph.load_edges(session)

    nodes = []
    for s in services:
        alive = await is_alive(s.name)
        nodes.append(GraphNode(name=s.name, status="up" if alive else "down"))

    return GraphOut(
        nodes=nodes,
        edges=[GraphEdge(source=a, target=b) for a, b in edges],
    )


async def _to_service_out(session: AsyncSession, service: ServiceRegistry) -> ServiceOut:
    deps = (
        await session.execute(
            select(ServiceRegistry.name)
            .join(ServiceDependency, ServiceDependency.depends_on_id == ServiceRegistry.id)
            .where(ServiceDependency.service_id == service.id)
        )
    ).scalars().all()
    alive = await is_alive(service.name)
    return ServiceOut(
        id=service.id,
        name=service.name,
        description=service.description,
        status="up" if alive else "down",
        dependencies=list(deps),
    )
