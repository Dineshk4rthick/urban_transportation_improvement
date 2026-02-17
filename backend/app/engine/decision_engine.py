"""
Decision Engine: the core orchestrator that evaluates hub state against rules,
resolves constraints, and produces executable synchronization actions.

Pipeline:
1. Build HubContext from current data
2. Evaluate all rules against context
3. Run constraint solver on proposed actions
4. Create SyncAction records for approved actions
5. Publish actions to event stream
"""
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.engine.hub_context import (
    HubContext, TrainContext, BusContext, CrowdContext,
    TrafficContext, CrowdReportContext,
)
from app.engine.rules.sync_rules import ALL_RULES, ProposedAction
from app.engine.constraint_solver import ConstraintSolver
from app.services.train_service import TrainService
from app.services.bus_service import BusService
from app.services.crowd_service import CrowdService
from app.services.traffic_service import TrafficService
from app.services.action_service import ActionService
from app.schemas.schemas import ActionCreate, ActionTypeEnum, ActionImpactEnum
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class DecisionEngine:
    """
    Evaluates the hub state and produces explainable synchronization actions.
    Runs on a configurable interval (default: every 10 seconds).
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID
        self.constraint_solver = ConstraintSolver()
        self.rules = ALL_RULES

    async def evaluate(self) -> list[ProposedAction]:
        """
        Full decision cycle:
        1. Build context
        2. Evaluate rules
        3. Solve constraints
        4. Create actions
        """
        logger.info("decision_engine_cycle_start")

        # Step 1: Build hub context
        ctx = await self._build_context()

        # Step 2: Evaluate all rules
        all_proposed: list[ProposedAction] = []
        for rule in self.rules:
            try:
                proposed = rule.evaluate(ctx)
                if proposed:
                    logger.info(
                        "rule_fired",
                        rule_id=rule.rule_id,
                        action_count=len(proposed),
                    )
                    all_proposed.extend(proposed)
            except Exception as e:
                logger.error(
                    "rule_evaluation_error",
                    rule_id=rule.rule_id,
                    error=str(e),
                )

        if not all_proposed:
            logger.info("decision_engine_cycle_end", actions=0)
            return []

        # Step 3: Constraint solving
        feasible = self.constraint_solver.solve(all_proposed, ctx)

        # Step 4: Persist actions
        action_svc = ActionService(self.db)
        created_actions = []
        for proposed in feasible:
            try:
                action_create = ActionCreate(
                    action_type=ActionTypeEnum(proposed.action_type),
                    impact=ActionImpactEnum(proposed.impact),
                    target_entity_type=proposed.target_entity_type,
                    target_entity_id=proposed.target_entity_id,
                    parameters=proposed.parameters,
                    reason=proposed.reason,
                    rule_id=proposed.rule_id,
                    confidence=proposed.confidence,
                    trigger_data=proposed.trigger_data,
                )
                action = await action_svc.create_action(action_create)
                created_actions.append(proposed)
            except Exception as e:
                logger.error(
                    "action_creation_error",
                    rule_id=proposed.rule_id,
                    error=str(e),
                )

        logger.info(
            "decision_engine_cycle_end",
            proposed=len(all_proposed),
            feasible=len(feasible),
            created=len(created_actions),
        )

        return created_actions

    async def _build_context(self) -> HubContext:
        """Build the hub context from all data services."""
        train_svc = TrainService(self.db)
        bus_svc = BusService(self.db)
        crowd_svc = CrowdService(self.db)
        traffic_svc = TrafficService(self.db)

        trains = await train_svc.get_upcoming_trains()
        buses = await bus_svc.get_active_buses()
        crowd = await crowd_svc.get_current_crowd()
        traffic = await traffic_svc.get_current_traffic()

        ctx = HubContext(
            hub_id=self.hub_id,
            timestamp=datetime.now(timezone.utc),
            trains=[
                TrainContext(
                    id=t.id,
                    train_number=t.train_number,
                    status=t.status.value if hasattr(t.status, 'value') else t.status,
                    delay_minutes=t.delay_minutes or 0,
                    scheduled_arrival=t.scheduled_arrival,
                    estimated_arrival=t.estimated_arrival,
                    passenger_load=t.passenger_load,
                    platform=t.platform,
                )
                for t in trains
            ],
            buses=[
                BusContext(
                    id=b.id,
                    bus_number=b.bus_number,
                    route_id=b.route_id,
                    status=b.status.value if hasattr(b.status, 'value') else b.status,
                    eta_to_hub_minutes=b.eta_to_hub_minutes,
                    is_held=b.is_held,
                    passenger_count=b.passenger_count or 0,
                    capacity=b.capacity or 50,
                    latitude=b.latitude,
                    longitude=b.longitude,
                )
                for b in buses
            ],
            crowd_zones=[
                CrowdContext(
                    zone=c.zone or "unknown",
                    density=c.density,
                    level=c.level.value if hasattr(c.level, 'value') else c.level,
                    estimated_count=c.estimated_count,
                    capacity=c.capacity,
                )
                for c in crowd
            ],
            traffic_segments=[
                TrafficContext(
                    segment_id=t.segment_id,
                    segment_name=t.segment_name,
                    direction=t.direction,
                    congestion_level=t.congestion_level,
                    average_speed_kmh=t.average_speed_kmh,
                    incident_reported=t.incident_reported,
                )
                for t in traffic
            ],
        )

        return ctx
