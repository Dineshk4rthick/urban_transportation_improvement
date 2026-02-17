"""
Bus telemetry ingestion, hold/release, and query endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import require_any_authenticated, require_operator, require_system
from app.services.bus_service import BusService
from app.schemas.schemas import BusUpdate, BusResponse, BusHoldRequest
from app.events.event_pipeline import event_pipeline, STREAM_BUS

router = APIRouter(prefix="/buses", tags=["Buses"])


@router.post("/", response_model=BusResponse, status_code=201)
async def ingest_bus_data(
    data: BusUpdate,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_system),
):
    """Ingest bus GPS telemetry from feed or simulator."""
    svc = BusService(db)
    bus = await svc.upsert_bus(data)

    await event_pipeline.publish_event(
        STREAM_BUS,
        "bus_update",
        {
            "bus_number": data.bus_number,
            "route_id": data.route_id,
            "status": data.status.value,
            "latitude": data.latitude,
            "longitude": data.longitude,
            "eta_minutes": data.eta_to_hub_minutes,
        },
    )

    return BusResponse.model_validate(bus)


@router.get("/", response_model=list[BusResponse])
async def get_buses(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get all active buses for the hub."""
    svc = BusService(db)
    buses = await svc.get_active_buses()
    return [BusResponse.model_validate(b) for b in buses]


@router.get("/held", response_model=list[BusResponse])
async def get_held_buses(
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_operator),
):
    """Get currently held buses."""
    svc = BusService(db)
    buses = await svc.get_held_buses()
    return [BusResponse.model_validate(b) for b in buses]


@router.post("/hold", response_model=BusResponse)
async def hold_bus(
    request: BusHoldRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    """Manually hold a bus at the station."""
    svc = BusService(db)
    try:
        bus = await svc.hold_bus(request)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    await event_pipeline.publish_event(
        STREAM_BUS,
        "bus_held",
        {
            "bus_id": request.bus_id,
            "hold_minutes": request.hold_minutes,
            "reason": request.reason,
            "operator": user["username"],
        },
    )

    return BusResponse.model_validate(bus)


@router.post("/{bus_id}/release", response_model=BusResponse)
async def release_bus(
    bus_id: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_operator),
):
    """Release a held bus."""
    svc = BusService(db)
    try:
        bus = await svc.release_bus(bus_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    await event_pipeline.publish_event(
        STREAM_BUS,
        "bus_released",
        {"bus_id": bus_id, "operator": user["username"]},
    )

    return BusResponse.model_validate(bus)


@router.get("/{bus_id}", response_model=BusResponse)
async def get_bus(
    bus_id: str,
    db: AsyncSession = Depends(get_db),
    _user: dict = Depends(require_any_authenticated),
):
    """Get a specific bus by ID."""
    svc = BusService(db)
    bus = await svc.get_bus_by_id(bus_id)
    if not bus:
        raise HTTPException(status_code=404, detail="Bus not found")
    return BusResponse.model_validate(bus)
