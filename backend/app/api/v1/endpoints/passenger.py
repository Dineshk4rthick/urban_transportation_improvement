"""
Passenger-facing endpoints: simplified ETAs, advisories, and updates.
No auth required for public ETA queries; auth for report submission.
"""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.services.train_service import TrainService
from app.services.bus_service import BusService
from app.services.crowd_service import CrowdService, classify_crowd_level
from app.schemas.schemas import (
    PassengerETAResponse, PassengerTrainInfo, PassengerBusInfo,
    TrainStatusEnum, BusStatusEnum, CrowdLevelEnum,
)
from app.core.config import settings

router = APIRouter(prefix="/passenger", tags=["Passenger"])


@router.get("/eta", response_model=PassengerETAResponse)
async def get_passenger_eta(
    db: AsyncSession = Depends(get_db),
):
    """
    Public endpoint: get passenger-friendly ETAs and advisories.
    No authentication required.
    """
    train_svc = TrainService(db)
    bus_svc = BusService(db)
    crowd_svc = CrowdService(db)

    trains = await train_svc.get_upcoming_trains(window_hours=1)
    buses = await bus_svc.get_active_buses()
    avg_density = await crowd_svc.get_average_density()

    # Classify crowd level
    crowd_level_model = classify_crowd_level(avg_density)
    crowd_level = CrowdLevelEnum(crowd_level_model.value)

    # Build advisories
    advisories = []
    delayed_trains = [t for t in trains if t.delay_minutes >= 3]
    if delayed_trains:
        for t in delayed_trains[:3]:
            advisories.append(
                f"Train {t.train_number} delayed by {t.delay_minutes} min"
            )

    held_buses = [b for b in buses if b.is_held]
    if held_buses:
        advisories.append(
            f"{len(held_buses)} bus(es) held for connecting passengers"
        )

    if crowd_level in (CrowdLevelEnum.HIGH, CrowdLevelEnum.CRITICAL):
        advisories.append(
            f"Station crowd level: {crowd_level.value}. "
            f"Consider alternate exits."
        )

    # Build response
    train_infos = [
        PassengerTrainInfo(
            train_number=t.train_number,
            line_name=t.line_name,
            destination=t.destination,
            platform=t.platform,
            scheduled_arrival=t.scheduled_arrival,
            estimated_arrival=t.estimated_arrival,
            delay_minutes=t.delay_minutes or 0,
            status=TrainStatusEnum(t.status.value if hasattr(t.status, 'value') else t.status),
        )
        for t in trains
    ]

    bus_infos = [
        PassengerBusInfo(
            bus_number=b.bus_number,
            route_name=b.route_name,
            eta_minutes=b.eta_to_hub_minutes,
            status=BusStatusEnum(b.status.value if hasattr(b.status, 'value') else b.status),
            is_held=b.is_held,
            crowd_level="low" if (b.passenger_count or 0) < (b.capacity or 50) * 0.5
                       else "moderate" if (b.passenger_count or 0) < (b.capacity or 50) * 0.8
                       else "high",
        )
        for b in buses
    ]

    return PassengerETAResponse(
        hub_id=settings.HUB_ID,
        trains=train_infos,
        buses=bus_infos,
        crowd_level=crowd_level,
        advisories=advisories,
        updated_at=datetime.now(timezone.utc),
    )
