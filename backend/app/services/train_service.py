"""
Train service: ingestion, status tracking, delay computation.
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Train, TrainStatus
from app.schemas.schemas import TrainUpdate, TrainResponse
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class TrainService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID

    async def upsert_train(self, data: TrainUpdate) -> Train:
        """Insert or update a train record for the hub."""
        result = await self.db.execute(
            select(Train).where(
                and_(
                    Train.train_number == data.train_number,
                    Train.hub_id == self.hub_id,
                    Train.scheduled_arrival == data.scheduled_arrival,
                )
            )
        )
        train = result.scalar_one_or_none()

        if train:
            # Update existing
            train.status = data.status
            train.delay_minutes = data.delay_minutes
            train.estimated_arrival = data.estimated_arrival
            train.platform = data.platform
            train.passenger_load = data.passenger_load
            train.source_feed = data.source_feed
            train.last_updated = datetime.now(timezone.utc)
            if data.status == TrainStatus.ARRIVED:
                train.actual_arrival = datetime.now(timezone.utc)
        else:
            # Create new
            train = Train(
                train_number=data.train_number,
                line_name=data.line_name,
                origin=data.origin,
                destination=data.destination,
                scheduled_arrival=data.scheduled_arrival,
                estimated_arrival=data.estimated_arrival or data.scheduled_arrival,
                delay_minutes=data.delay_minutes,
                status=data.status,
                platform=data.platform,
                passenger_load=data.passenger_load,
                hub_id=self.hub_id,
                source_feed=data.source_feed,
            )
            self.db.add(train)

        await self.db.flush()
        logger.info(
            "train_upserted",
            train_number=data.train_number,
            status=data.status,
            delay=data.delay_minutes,
        )
        return train

    async def get_upcoming_trains(
        self,
        window_hours: int = 2,
    ) -> list[Train]:
        """Get trains expected within the next N hours."""
        now = datetime.now(timezone.utc)
        cutoff = now + timedelta(hours=window_hours)
        result = await self.db.execute(
            select(Train)
            .where(
                and_(
                    Train.hub_id == self.hub_id,
                    Train.scheduled_arrival >= now - timedelta(minutes=30),
                    Train.scheduled_arrival <= cutoff,
                    Train.status.notin_([TrainStatus.DEPARTED, TrainStatus.CANCELLED]),
                )
            )
            .order_by(Train.scheduled_arrival)
        )
        return list(result.scalars().all())

    async def get_delayed_trains(self, min_delay_minutes: int = 3) -> list[Train]:
        """Get currently delayed trains above threshold."""
        result = await self.db.execute(
            select(Train).where(
                and_(
                    Train.hub_id == self.hub_id,
                    Train.delay_minutes >= min_delay_minutes,
                    Train.status == TrainStatus.DELAYED,
                )
            )
        )
        return list(result.scalars().all())

    async def get_train_by_id(self, train_id: str) -> Optional[Train]:
        result = await self.db.execute(
            select(Train).where(Train.id == train_id)
        )
        return result.scalar_one_or_none()
