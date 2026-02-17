"""
Crowd monitoring service: station crowd density tracking and level classification.
"""
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import StationCrowd, CrowdLevel
from app.schemas.schemas import CrowdUpdate
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


def classify_crowd_level(density: float) -> CrowdLevel:
    """Classify crowd density into discrete levels."""
    if density >= settings.ENGINE_CROWD_CRITICAL_THRESHOLD:
        return CrowdLevel.CRITICAL
    elif density >= settings.ENGINE_CROWD_WARNING_THRESHOLD:
        return CrowdLevel.HIGH
    elif density >= 0.4:
        return CrowdLevel.MODERATE
    return CrowdLevel.LOW


class CrowdService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID

    async def record_crowd_reading(self, data: CrowdUpdate) -> StationCrowd:
        """Record a crowd density reading for a zone."""
        level = classify_crowd_level(data.density)
        reading = StationCrowd(
            hub_id=self.hub_id,
            zone=data.zone,
            density=data.density,
            level=level,
            estimated_count=data.estimated_count,
            capacity=data.capacity,
            source=data.source,
        )
        self.db.add(reading)
        await self.db.flush()

        logger.info(
            "crowd_reading_recorded",
            zone=data.zone,
            density=data.density,
            level=level.value,
        )
        return reading

    async def get_current_crowd(self) -> list[StationCrowd]:
        """Get the latest crowd reading per zone (within last 5 minutes)."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)

        # Subquery to get latest timestamp per zone
        subq = (
            select(
                StationCrowd.zone,
                func.max(StationCrowd.timestamp).label("max_ts"),
            )
            .where(
                and_(
                    StationCrowd.hub_id == self.hub_id,
                    StationCrowd.timestamp >= cutoff,
                )
            )
            .group_by(StationCrowd.zone)
            .subquery()
        )

        result = await self.db.execute(
            select(StationCrowd).join(
                subq,
                and_(
                    StationCrowd.zone == subq.c.zone,
                    StationCrowd.timestamp == subq.c.max_ts,
                ),
            )
        )
        return list(result.scalars().all())

    async def get_crowd_history(
        self,
        zone: str = None,
        hours: int = 1,
    ) -> list[StationCrowd]:
        """Get crowd density history for analysis."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        query = select(StationCrowd).where(
            and_(
                StationCrowd.hub_id == self.hub_id,
                StationCrowd.timestamp >= cutoff,
            )
        )
        if zone:
            query = query.where(StationCrowd.zone == zone)
        query = query.order_by(StationCrowd.timestamp.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_average_density(self) -> float:
        """Get average crowd density across all zones."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
        result = await self.db.execute(
            select(func.avg(StationCrowd.density)).where(
                and_(
                    StationCrowd.hub_id == self.hub_id,
                    StationCrowd.timestamp >= cutoff,
                )
            )
        )
        avg = result.scalar()
        return float(avg) if avg else 0.0
