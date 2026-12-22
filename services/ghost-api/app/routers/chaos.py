from fastapi import APIRouter, HTTPException, Query

from ..config import settings
from ..docker_chaos import trigger_chaos, trigger_infra_chaos
from ..schemas import ChaosOut
from ..ws_manager import manager

router = APIRouter(prefix="/chaos", tags=["chaos"])


@router.post("", response_model=ChaosOut)
async def chaos():
    try:
        killed = await trigger_chaos()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"could not stop a container: {exc}") from exc

    await manager.broadcast(
        {
            "channel": "ghost",
            "event": "chaos_triggered",
            "service_name": killed,
            "recovers_in_seconds": settings.chaos_recovery_seconds,
        }
    )
    return ChaosOut(killed=killed, recovers_in_seconds=settings.chaos_recovery_seconds)


@router.post("/infra", response_model=ChaosOut)
async def infra_chaos(
    target: str = Query(..., description="postgres | mongo | rabbitmq | redis | kafka"),
    seconds: int = Query(default=10, ge=3, le=120),
):
    """Stops a real shared infrastructure container for `seconds`. Every service depending on
    it (which, for postgres/rabbitmq, is everything) will genuinely fail requests until it's
    back — this is a real outage, not a mocked error response."""
    try:
        killed = await trigger_infra_chaos(target, seconds)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"could not stop {target}: {exc}") from exc

    await manager.broadcast(
        {
            "channel": "ghost",
            "event": "infra_chaos_triggered",
            "target": target,
            "container": killed,
            "recovers_in_seconds": seconds,
        }
    )
    return ChaosOut(killed=killed, recovers_in_seconds=seconds)
