"""
Traffic service: road congestion tracking near the hub.
"""
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import RoadTraffic
from app.schemas.schemas import TrafficUpdate
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class TrafficService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID

    async def record_traffic(self, data: TrafficUpdate) -> RoadTraffic:
        """Record a traffic reading for a road segment."""
        reading = RoadTraffic(
            hub_id=self.hub_id,
            segment_id=data.segment_id,
            segment_name=data.segment_name,
            direction=data.direction,
            congestion_level=data.congestion_level,
            average_speed_kmh=data.average_speed_kmh,
            free_flow_speed_kmh=data.free_flow_speed_kmh,
            travel_time_seconds=data.travel_time_seconds,
            free_flow_travel_time_seconds=data.free_flow_travel_time_seconds,
            incident_reported=data.incident_reported,
            source=data.source,
        )
        self.db.add(reading)
        await self.db.flush()

        logger.info(
            "traffic_recorded",
            segment=data.segment_id,
            congestion=data.congestion_level,
        )
        return reading

    async def get_current_traffic(self) -> list[RoadTraffic]:
        """Get latest traffic reading per road segment."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)

        subq = (
            select(
                RoadTraffic.segment_id,
                func.max(RoadTraffic.timestamp).label("max_ts"),
            )
            .where(
                and_(
                    RoadTraffic.hub_id == self.hub_id,
                    RoadTraffic.timestamp >= cutoff,
                )
            )
            .group_by(RoadTraffic.segment_id)
            .subquery()
        )

        result = await self.db.execute(
            select(RoadTraffic).join(
                subq,
                and_(
                    RoadTraffic.segment_id == subq.c.segment_id,
                    RoadTraffic.timestamp == subq.c.max_ts,
                ),
            )
        )
        return list(result.scalars().all())

    async def get_average_congestion(self) -> float:
        """Get average congestion across all tracked road segments."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=10)
        result = await self.db.execute(
            select(func.avg(RoadTraffic.congestion_level)).where(
                and_(
                    RoadTraffic.hub_id == self.hub_id,
                    RoadTraffic.timestamp >= cutoff,
                )
            )
        )
        avg = result.scalar()
        return float(avg) if avg else 0.0

    async def has_incidents(self) -> bool:
        """Check if any road segment has an active incident."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=15)
        result = await self.db.execute(
            select(func.count(RoadTraffic.id)).where(
                and_(
                    RoadTraffic.hub_id == self.hub_id,
                    RoadTraffic.incident_reported == True,
                    RoadTraffic.timestamp >= cutoff,
                )
            )
        )
        return result.scalar() > 0
