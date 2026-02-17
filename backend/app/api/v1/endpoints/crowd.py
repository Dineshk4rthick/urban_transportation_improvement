"""
Station crowd monitoring endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_any_authenticated, require_system
from app.services.crowd_service import CrowdService
from app.schemas.schemas import CrowdUpdate, CrowdResponse
from app.events.event_pipeline import event_pipeline, STREAM_CROWD

router = APIRouter(prefix="/crowd", tags=["Crowd"])


@router.post("/", response_model=CrowdResponse, status_code=201)
async def ingest_crowd_data(
    data: CrowdUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_system),
):
    """Ingest station crowd density reading."""
    svc = CrowdService(db)
    reading = await svc.record_crowd_reading(data)

    await event_pipeline.publish_event(
        STREAM_CROWD,
        "crowd_update",
        {
            "zone": data.zone,
            "density": data.density,
            "level": reading.level.value,
        },
    )

    return CrowdResponse.model_validate(reading)


@router.get("/", response_model=list[CrowdResponse])
async def get_current_crowd(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get current crowd density across all zones."""
    svc = CrowdService(db)
    readings = await svc.get_current_crowd()
    return [CrowdResponse.model_validate(r) for r in readings]


@router.get("/history", response_model=list[CrowdResponse])
async def get_crowd_history(
    zone: str = None,
    hours: int = 1,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get crowd density history."""
    svc = CrowdService(db)
    readings = await svc.get_crowd_history(zone=zone, hours=hours)
    return [CrowdResponse.model_validate(r) for r in readings]
