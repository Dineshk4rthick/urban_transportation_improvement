"""
Road traffic monitoring endpoints.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_any_authenticated, require_system
from app.services.traffic_service import TrafficService
from app.schemas.schemas import TrafficUpdate, TrafficResponse
from app.events.event_pipeline import event_pipeline, STREAM_TRAFFIC

router = APIRouter(prefix="/traffic", tags=["Traffic"])


@router.post("/", response_model=TrafficResponse, status_code=201)
async def ingest_traffic_data(
    data: TrafficUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_system),
):
    """Ingest road traffic data from feed or simulator."""
    svc = TrafficService(db)
    reading = await svc.record_traffic(data)

    await event_pipeline.publish_event(
        STREAM_TRAFFIC,
        "traffic_update",
        {
            "segment_id": data.segment_id,
            "congestion": data.congestion_level,
            "incident": data.incident_reported,
        },
    )

    return TrafficResponse.model_validate(reading)


@router.get("/", response_model=list[TrafficResponse])
async def get_current_traffic(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get current traffic conditions near the hub."""
    svc = TrafficService(db)
    readings = await svc.get_current_traffic()
    return [TrafficResponse.model_validate(r) for r in readings]
