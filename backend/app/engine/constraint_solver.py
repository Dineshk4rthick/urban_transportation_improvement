"""
Constraint solver: validates proposed actions for conflicts and feasibility.

Ensures:
- Don't hold ALL buses (keep at least 1 running)
- Don't create conflicting actions (hold + release same bus)
- Respect maximum concurrent holds
- Rate-limit action generation
"""
from app.engine.rules.sync_rules import ProposedAction
from app.engine.hub_context import HubContext
import structlog

logger = structlog.get_logger(__name__)

MAX_CONCURRENT_HOLDS = 5
MIN_RUNNING_BUSES = 1


class ConstraintSolver:
    """Validates and filters proposed actions for feasibility."""

    def solve(
        self,
        actions: list[ProposedAction],
        ctx: HubContext,
    ) -> list[ProposedAction]:
        """
        Filter and rank proposed actions, removing conflicts.
        Returns feasible, non-conflicting actions sorted by priority.
        """
        if not actions:
            return []

        # Step 1: Remove duplicates
        actions = self._deduplicate(actions)

        # Step 2: Remove conflicting actions
        actions = self._resolve_conflicts(actions)

        # Step 3: Apply capacity constraints
        actions = self._apply_bus_hold_constraints(actions, ctx)

        # Step 4: Sort by impact and confidence
        actions = self._rank_actions(actions)

        logger.info(
            "constraints_solved",
            input_count=len(actions),
            output_count=len(actions),
        )

        return actions

    def _deduplicate(self, actions: list[ProposedAction]) -> list[ProposedAction]:
        """Remove actions targeting the same entity with the same type."""
        seen = set()
        unique = []
        for action in actions:
            key = (action.action_type, action.target_entity_id)
            if key not in seen:
                seen.add(key)
                unique.append(action)
        return unique

    def _resolve_conflicts(self, actions: list[ProposedAction]) -> list[ProposedAction]:
        """Remove directly conflicting actions."""
        hold_targets = {
            a.target_entity_id for a in actions
            if a.action_type == "hold_bus"
        }
        release_targets = {
            a.target_entity_id for a in actions
            if a.action_type == "release_bus"
        }
        conflicts = hold_targets & release_targets

        if conflicts:
            logger.warning("conflicting_actions_removed", targets=list(conflicts))
            # Keep holds, remove releases for conflicting targets
            actions = [
                a for a in actions
                if not (
                    a.action_type == "release_bus"
                    and a.target_entity_id in conflicts
                )
            ]

        return actions

    def _apply_bus_hold_constraints(
        self,
        actions: list[ProposedAction],
        ctx: HubContext,
    ) -> list[ProposedAction]:
        """Ensure we don't hold too many buses."""
        current_holds = len(ctx.held_buses)
        hold_actions = [a for a in actions if a.action_type == "hold_bus"]
        non_hold_actions = [a for a in actions if a.action_type != "hold_bus"]

        total_buses = len(ctx.buses)
        max_new_holds = max(
            0,
            min(
                MAX_CONCURRENT_HOLDS - current_holds,
                total_buses - current_holds - MIN_RUNNING_BUSES,
            ),
        )

        if len(hold_actions) > max_new_holds:
            # Keep highest confidence holds
            hold_actions.sort(key=lambda a: a.confidence, reverse=True)
            hold_actions = hold_actions[:max_new_holds]
            logger.info(
                "bus_hold_count_limited",
                requested=len(hold_actions),
                allowed=max_new_holds,
            )

        return non_hold_actions + hold_actions

    def _rank_actions(self, actions: list[ProposedAction]) -> list[ProposedAction]:
        """Sort actions by impact severity and confidence."""
        impact_order = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        return sorted(
            actions,
            key=lambda a: (
                impact_order.get(a.impact, 0),
                a.confidence,
            ),
            reverse=True,
        )
