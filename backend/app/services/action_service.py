"""
Action service: manages synchronization actions lifecycle.
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import SyncAction, ActionType, ActionStatus, ActionImpact, AuditLog
from app.schemas.schemas import ActionCreate, ActionApproval
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class ActionService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID

    async def create_action(self, data: ActionCreate) -> SyncAction:
        """Create a new synchronization action."""
        # High-impact actions start as proposed (require approval)
        requires_approval = self._requires_approval(data.impact)
        initial_status = (
            ActionStatus.PROPOSED if requires_approval else ActionStatus.APPROVED
        )

        action = SyncAction(
            hub_id=self.hub_id,
            action_type=data.action_type,
            impact=data.impact,
            status=initial_status,
            target_entity_type=data.target_entity_type,
            target_entity_id=data.target_entity_id,
            parameters=data.parameters,
            reason=data.reason,
            rule_id=data.rule_id,
            confidence=data.confidence,
            trigger_data=data.trigger_data,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
        )
        self.db.add(action)
        await self.db.flush()

        logger.info(
            "action_created",
            action_id=action.id,
            type=data.action_type,
            impact=data.impact,
            status=initial_status,
            requires_approval=requires_approval,
        )
        return action

    async def approve_action(
        self,
        action_id: str,
        approval: ActionApproval,
        user_id: str,
    ) -> SyncAction:
        """Approve or reject a proposed action."""
        result = await self.db.execute(
            select(SyncAction).where(SyncAction.id == action_id)
        )
        action = result.scalar_one_or_none()
        if not action:
            raise ValueError(f"Action {action_id} not found")

        if action.status != ActionStatus.PROPOSED:
            raise ValueError(f"Action {action_id} is not in proposed state")

        if approval.approved:
            action.status = ActionStatus.APPROVED
            action.approved_by = user_id
        else:
            action.status = ActionStatus.REJECTED
            action.approved_by = user_id

        action.updated_at = datetime.now(timezone.utc)

        # Audit log
        audit = AuditLog(
            user_id=user_id,
            action="approve_action" if approval.approved else "reject_action",
            entity_type="sync_action",
            entity_id=action_id,
            details={"comment": approval.comment},
        )
        self.db.add(audit)

        logger.info(
            "action_approval",
            action_id=action_id,
            approved=approval.approved,
            user_id=user_id,
        )
        return action

    async def mark_executed(self, action_id: str) -> SyncAction:
        """Mark an approved action as executed."""
        result = await self.db.execute(
            select(SyncAction).where(SyncAction.id == action_id)
        )
        action = result.scalar_one_or_none()
        if not action:
            raise ValueError(f"Action {action_id} not found")

        action.status = ActionStatus.EXECUTED
        action.executed_at = datetime.now(timezone.utc)
        return action

    async def get_active_actions(self) -> list[SyncAction]:
        """Get all non-terminal actions."""
        result = await self.db.execute(
            select(SyncAction).where(
                and_(
                    SyncAction.hub_id == self.hub_id,
                    SyncAction.status.in_([
                        ActionStatus.PROPOSED,
                        ActionStatus.APPROVED,
                    ]),
                )
            ).order_by(SyncAction.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_pending_approvals(self) -> list[SyncAction]:
        """Get actions awaiting operator approval."""
        result = await self.db.execute(
            select(SyncAction).where(
                and_(
                    SyncAction.hub_id == self.hub_id,
                    SyncAction.status == ActionStatus.PROPOSED,
                )
            ).order_by(SyncAction.created_at.desc())
        )
        return list(result.scalars().all())

    async def expire_old_actions(self):
        """Expire actions past their expiry window."""
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(SyncAction).where(
                and_(
                    SyncAction.status.in_([
                        ActionStatus.PROPOSED,
                        ActionStatus.APPROVED,
                    ]),
                    SyncAction.expires_at <= now,
                )
            )
        )
        expired = result.scalars().all()
        for action in expired:
            action.status = ActionStatus.EXPIRED
            logger.info("action_expired", action_id=action.id)
        return list(expired)

    async def get_action_history(self, limit: int = 50) -> list[SyncAction]:
        """Get recent action history."""
        result = await self.db.execute(
            select(SyncAction)
            .where(SyncAction.hub_id == self.hub_id)
            .order_by(SyncAction.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    def _requires_approval(self, impact: ActionImpact) -> bool:
        """Determine if action impact level requires operator approval."""
        threshold = settings.ENGINE_ACTION_APPROVAL_REQUIRED_IMPACT
        impact_order = {"low": 0, "medium": 1, "high": 2, "critical": 3}
        return impact_order.get(impact.value, 0) >= impact_order.get(threshold, 2)
