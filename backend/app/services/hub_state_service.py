"""
Hub state service: aggregates all data sources into a unified hub state.
"""
from datetime import datetime, timezone
import hashlib
import json
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.train_service import TrainService
from app.services.bus_service import BusService
from app.services.crowd_service import CrowdService
from app.services.traffic_service import TrafficService
from app.services.action_service import ActionService
from app.models.models import HubStateSnapshot, CrowdLevel
from app.schemas.schemas import (
    HubStateResponse, HubSummary, TrainResponse, BusResponse,
    CrowdResponse, TrafficResponse, ActionResponse, CrowdReportResponse,
    CrowdLevelEnum,
)
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class HubStateService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID
        self.train_svc = TrainService(db)
        self.bus_svc = BusService(db)
        self.crowd_svc = CrowdService(db)
        self.traffic_svc = TrafficService(db)
        self.action_svc = ActionService(db)

    async def get_full_state(self) -> HubStateResponse:
        """Build the complete hub state from all data sources."""
        trains = await self.train_svc.get_upcoming_trains()
        buses = await self.bus_svc.get_active_buses()
        crowd = await self.crowd_svc.get_current_crowd()
        traffic = await self.traffic_svc.get_current_traffic()
        actions = await self.action_svc.get_active_actions()

        # Build summary
        delayed_trains = [t for t in trains if t.delay_minutes > 0]
        held_buses = [b for b in buses if b.is_held]
        crowd_densities = [c.density for c in crowd] if crowd else [0.0]
        traffic_congestions = [t.congestion_level for t in traffic] if traffic else [0.0]

        avg_crowd = sum(crowd_densities) / len(crowd_densities) if crowd_densities else 0.0
        max_crowd = max(crowd_densities) if crowd_densities else 0.0
        avg_traffic = sum(traffic_congestions) / len(traffic_congestions) if traffic_congestions else 0.0
        max_traffic = max(traffic_congestions) if traffic_congestions else 0.0

        # Determine sync status
        sync_status = "normal"
        if max_crowd >= settings.ENGINE_CROWD_CRITICAL_THRESHOLD or len(delayed_trains) >= 3:
            sync_status = "critical"
        elif max_crowd >= settings.ENGINE_CROWD_WARNING_THRESHOLD or len(delayed_trains) >= 1:
            sync_status = "alert"

        # Determine crowd level
        if avg_crowd >= settings.ENGINE_CROWD_CRITICAL_THRESHOLD:
            crowd_level = CrowdLevelEnum.CRITICAL
        elif avg_crowd >= settings.ENGINE_CROWD_WARNING_THRESHOLD:
            crowd_level = CrowdLevelEnum.HIGH
        elif avg_crowd >= 0.4:
            crowd_level = CrowdLevelEnum.MODERATE
        else:
            crowd_level = CrowdLevelEnum.LOW

        summary = HubSummary(
            train_count_expected=len(trains),
            train_count_delayed=len(delayed_trains),
            avg_train_delay_minutes=(
                sum(t.delay_minutes for t in delayed_trains) / len(delayed_trains)
                if delayed_trains else 0.0
            ),
            max_train_delay_minutes=(
                max(t.delay_minutes for t in delayed_trains)
                if delayed_trains else 0.0
            ),
            bus_count_active=len(buses),
            bus_count_held=len(held_buses),
            avg_bus_eta_minutes=(
                sum(b.eta_to_hub_minutes for b in buses if b.eta_to_hub_minutes)
                / max(len([b for b in buses if b.eta_to_hub_minutes]), 1)
            ),
            crowd_density_avg=round(avg_crowd, 3),
            crowd_density_max=round(max_crowd, 3),
            crowd_level=crowd_level,
            traffic_congestion_avg=round(avg_traffic, 3),
            traffic_congestion_max=round(max_traffic, 3),
            active_reports_count=0,  # Updated when reports are loaded
            active_actions_count=len(actions),
            sync_status=sync_status,
        )

        now = datetime.now(timezone.utc)

        return HubStateResponse(
            hub_id=self.hub_id,
            timestamp=now,
            trains=[TrainResponse.model_validate(t) for t in trains],
            buses=[BusResponse.model_validate(b) for b in buses],
            crowd=[CrowdResponse.model_validate(c) for c in crowd],
            traffic=[TrafficResponse.model_validate(t) for t in traffic],
            active_actions=[ActionResponse.model_validate(a) for a in actions],
            active_reports=[],  # Populated separately
            summary=summary,
        )

    async def save_snapshot(self, state: HubStateResponse) -> HubStateSnapshot:
        """Persist a hub state snapshot for historical analysis."""
        state_data = state.summary.model_dump_json()
        state_hash = hashlib.sha256(state_data.encode()).hexdigest()[:16]

        snapshot = HubStateSnapshot(
            hub_id=self.hub_id,
            train_count_expected=state.summary.train_count_expected,
            train_count_delayed=state.summary.train_count_delayed,
            avg_train_delay_minutes=state.summary.avg_train_delay_minutes,
            max_train_delay_minutes=state.summary.max_train_delay_minutes,
            bus_count_active=state.summary.bus_count_active,
            bus_count_held=state.summary.bus_count_held,
            avg_bus_eta_minutes=state.summary.avg_bus_eta_minutes,
            crowd_density_avg=state.summary.crowd_density_avg,
            crowd_density_max=state.summary.crowd_density_max,
            crowd_level=CrowdLevel(state.summary.crowd_level.value),
            traffic_congestion_avg=state.summary.traffic_congestion_avg,
            traffic_congestion_max=state.summary.traffic_congestion_max,
            active_reports_count=state.summary.active_reports_count,
            active_actions_count=state.summary.active_actions_count,
            state_hash=state_hash,
        )
        self.db.add(snapshot)
        await self.db.flush()
        return snapshot
