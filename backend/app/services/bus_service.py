"""
Bus service: GPS telemetry ingestion, hold/release, ETA computation.
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Bus, BusTelemetry, BusStatus
from app.schemas.schemas import BusUpdate, BusHoldRequest
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class BusService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID

    async def upsert_bus(self, data: BusUpdate) -> Bus:
        """Insert or update a bus record and store telemetry."""
        result = await self.db.execute(
            select(Bus).where(
                and_(
                    Bus.bus_number == data.bus_number,
                    Bus.hub_id == self.hub_id,
                )
            )
        )
        bus = result.scalar_one_or_none()

        if bus:
            bus.route_id = data.route_id
            bus.route_name = data.route_name
            bus.status = data.status
            bus.latitude = data.latitude
            bus.longitude = data.longitude
            bus.heading = data.heading
            bus.speed_kmh = data.speed_kmh
            bus.current_stop = data.current_stop
            bus.next_stop = data.next_stop
            bus.eta_to_hub_minutes = data.eta_to_hub_minutes
            bus.scheduled_departure = data.scheduled_departure
            bus.passenger_count = data.passenger_count
            bus.capacity = data.capacity
            bus.last_updated = datetime.now(timezone.utc)
        else:
            bus = Bus(
                bus_number=data.bus_number,
                route_id=data.route_id,
                route_name=data.route_name,
                status=data.status,
                latitude=data.latitude,
                longitude=data.longitude,
                heading=data.heading,
                speed_kmh=data.speed_kmh,
                current_stop=data.current_stop,
                next_stop=data.next_stop,
                eta_to_hub_minutes=data.eta_to_hub_minutes,
                scheduled_departure=data.scheduled_departure,
                passenger_count=data.passenger_count,
                capacity=data.capacity,
                hub_id=self.hub_id,
            )
            self.db.add(bus)

        await self.db.flush()

        # Store telemetry point
        telemetry = BusTelemetry(
            bus_id=bus.id,
            latitude=data.latitude,
            longitude=data.longitude,
            speed_kmh=data.speed_kmh,
            heading=data.heading,
            passenger_count=data.passenger_count,
        )
        self.db.add(telemetry)

        logger.info(
            "bus_upserted",
            bus_number=data.bus_number,
            status=data.status,
            eta=data.eta_to_hub_minutes,
        )
        return bus

    async def hold_bus(self, request: BusHoldRequest) -> Bus:
        """Place a hold on an outgoing bus."""
        result = await self.db.execute(
            select(Bus).where(Bus.id == request.bus_id)
        )
        bus = result.scalar_one_or_none()
        if not bus:
            raise ValueError(f"Bus {request.bus_id} not found")

        max_hold = settings.ENGINE_BUS_HOLD_MAX_MINUTES
        hold_minutes = min(request.hold_minutes, max_hold)

        bus.is_held = True
        bus.hold_until = datetime.now(timezone.utc) + timedelta(minutes=hold_minutes)
        bus.hold_reason = request.reason
        bus.status = BusStatus.HELD
        bus.last_updated = datetime.now(timezone.utc)

        logger.info(
            "bus_held",
            bus_id=request.bus_id,
            hold_minutes=hold_minutes,
            reason=request.reason,
        )
        return bus

    async def release_bus(self, bus_id: str) -> Bus:
        """Release a held bus."""
        result = await self.db.execute(select(Bus).where(Bus.id == bus_id))
        bus = result.scalar_one_or_none()
        if not bus:
            raise ValueError(f"Bus {bus_id} not found")

        bus.is_held = False
        bus.hold_until = None
        bus.hold_reason = None
        bus.status = BusStatus.AT_STOP
        bus.last_updated = datetime.now(timezone.utc)

        logger.info("bus_released", bus_id=bus_id)
        return bus

    async def get_active_buses(self) -> list[Bus]:
        """Get all active buses for the hub."""
        result = await self.db.execute(
            select(Bus).where(
                and_(
                    Bus.hub_id == self.hub_id,
                    Bus.status.notin_([BusStatus.OUT_OF_SERVICE]),
                )
            )
        )
        return list(result.scalars().all())

    async def get_held_buses(self) -> list[Bus]:
        """Get all currently held buses."""
        result = await self.db.execute(
            select(Bus).where(
                and_(
                    Bus.hub_id == self.hub_id,
                    Bus.is_held == True,
                )
            )
        )
        return list(result.scalars().all())

    async def release_expired_holds(self):
        """Auto-release buses whose hold has expired."""
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(Bus).where(
                and_(
                    Bus.is_held == True,
                    Bus.hold_until <= now,
                )
            )
        )
        expired = result.scalars().all()
        for bus in expired:
            bus.is_held = False
            bus.hold_until = None
            bus.status = BusStatus.AT_STOP
            logger.info("bus_hold_expired", bus_id=bus.id)
        return list(expired)

    async def get_bus_by_id(self, bus_id: str) -> Optional[Bus]:
        result = await self.db.execute(select(Bus).where(Bus.id == bus_id))
        return result.scalar_one_or_none()
