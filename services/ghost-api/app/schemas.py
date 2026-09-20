from datetime import datetime

from pydantic import BaseModel


class ServiceRegisterIn(BaseModel):
    name: str
    description: str | None = None
    dependencies: list[str] = []


class ServiceOut(BaseModel):
    id: int
    name: str
    description: str | None
    status: str  # up | down
    dependencies: list[str]


class HeartbeatIn(BaseModel):
    service_name: str
    latency_ms: float = 0.0


class HeartbeatAck(BaseModel):
    status: str
    service_name: str


class IncidentOut(BaseModel):
    id: int
    service_name: str
    kind: str
    status: str
    blast_radius: list[str]
    detail: str | None
    started_at: datetime
    resolved_at: datetime | None

    class Config:
        from_attributes = True


class GraphNode(BaseModel):
    name: str
    status: str  # up | down | degraded
    in_blast_radius: bool = False


class GraphEdge(BaseModel):
    source: str
    target: str


class GraphOut(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]


class ChaosOut(BaseModel):
    killed: str
    recovers_in_seconds: int
