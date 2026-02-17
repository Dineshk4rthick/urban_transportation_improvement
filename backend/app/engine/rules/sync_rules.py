"""
Synchronization rules: each rule evaluates the hub context and proposes actions.

Rules are modular, testable, and self-documenting. Each rule:
1. Checks preconditions (should this rule fire?)
2. Evaluates thresholds
3. Proposes actions with explanations and confidence scores
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
from app.engine.hub_context import HubContext
from app.core.config import settings


@dataclass
class ProposedAction:
    """An action proposed by a rule, with full explanation."""
    action_type: str
    impact: str  # low | medium | high | critical
    target_entity_type: Optional[str] = None
    target_entity_id: Optional[str] = None
    parameters: Optional[dict] = None
    reason: str = ""
    rule_id: str = ""
    confidence: float = 1.0
    trigger_data: Optional[dict] = None


class SyncRule(ABC):
    """Base class for all synchronization rules."""

    @property
    @abstractmethod
    def rule_id(self) -> str:
        """Unique identifier for this rule."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """Human-readable description."""
        ...

    @abstractmethod
    def evaluate(self, ctx: HubContext) -> list[ProposedAction]:
        """Evaluate the rule against current hub state. Return proposed actions."""
        ...


# ── Rule: Train Delay → Hold Feeder Buses ─────────────────────────

class TrainDelayBusHoldRule(SyncRule):
    """
    When a train is delayed beyond threshold, hold outgoing feeder buses
    for a bounded window so connecting passengers aren't stranded.
    """

    @property
    def rule_id(self) -> str:
        return "RULE_TRAIN_DELAY_BUS_HOLD"

    @property
    def description(self) -> str:
        return (
            "Hold outgoing feeder buses when a train is delayed beyond "
            f"{settings.ENGINE_TRAIN_DELAY_TRIGGER_MINUTES} minutes, "
            f"up to {settings.ENGINE_BUS_HOLD_MAX_MINUTES} minutes maximum hold."
        )

    def evaluate(self, ctx: HubContext) -> list[ProposedAction]:
        actions = []
        threshold = settings.ENGINE_TRAIN_DELAY_TRIGGER_MINUTES
        max_hold = settings.ENGINE_BUS_HOLD_MAX_MINUTES

        for train in ctx.delayed_trains:
            if train.delay_minutes < threshold:
                continue

            # Calculate hold time: min of delay and max_hold
            hold_minutes = min(train.delay_minutes, max_hold)

            # Don't hold too many buses at once
            available = ctx.available_buses
            if len(available) <= 1:
                continue  # Keep at least one bus running

            # Hold up to 2/3 of available buses
            buses_to_hold = available[:max(1, len(available) * 2 // 3)]

            for bus in buses_to_hold:
                actions.append(ProposedAction(
                    action_type="hold_bus",
                    impact="high" if train.delay_minutes >= 10 else "medium",
                    target_entity_type="bus",
                    target_entity_id=bus.id,
                    parameters={
                        "hold_minutes": hold_minutes,
                        "triggering_train": train.train_number,
                    },
                    reason=(
                        f"Train {train.train_number} delayed by {train.delay_minutes} min. "
                        f"Holding bus {bus.bus_number} (route {bus.route_id}) for {hold_minutes} min "
                        f"to allow passenger connections."
                    ),
                    rule_id=self.rule_id,
                    confidence=min(0.9, 0.5 + train.delay_minutes * 0.05),
                    trigger_data={
                        "train_number": train.train_number,
                        "delay_minutes": train.delay_minutes,
                        "bus_number": bus.bus_number,
                    },
                ))

        return actions


# ── Rule: Crowd Critical → Advisory + Signal Priority ─────────────

class CrowdCriticalRule(SyncRule):
    """
    When station crowd density exceeds critical threshold, issue crowd
    advisory and request traffic signal priority at station exits.
    """

    @property
    def rule_id(self) -> str:
        return "RULE_CROWD_CRITICAL"

    @property
    def description(self) -> str:
        return (
            "When crowd density exceeds "
            f"{settings.ENGINE_CROWD_CRITICAL_THRESHOLD}, "
            "issue crowd advisory and request signal priority."
        )

    def evaluate(self, ctx: HubContext) -> list[ProposedAction]:
        actions = []

        for zone in ctx.critical_zones:
            actions.append(ProposedAction(
                action_type="crowd_advisory",
                impact="high",
                target_entity_type="zone",
                target_entity_id=zone.zone,
                parameters={"density": zone.density, "zone": zone.zone},
                reason=(
                    f"Zone '{zone.zone}' crowd density at {zone.density:.0%}, "
                    f"exceeding critical threshold of "
                    f"{settings.ENGINE_CROWD_CRITICAL_THRESHOLD:.0%}. "
                    f"Issuing crowd advisory for passenger safety."
                ),
                rule_id=self.rule_id,
                confidence=0.95,
                trigger_data={"zone": zone.zone, "density": zone.density},
            ))

            # Request signal priority at exits
            actions.append(ProposedAction(
                action_type="signal_priority",
                impact="medium",
                target_entity_type="signal",
                target_entity_id=f"exit_{zone.zone}",
                parameters={
                    "priority_direction": "outbound",
                    "duration_minutes": 10,
                },
                reason=(
                    f"Critical crowd at zone '{zone.zone}' ({zone.density:.0%}). "
                    f"Requesting green priority for outbound traffic at station exits "
                    f"to expedite crowd dispersal."
                ),
                rule_id=self.rule_id,
                confidence=0.85,
                trigger_data={"zone": zone.zone, "density": zone.density},
            ))

        return actions


# ── Rule: Traffic Congestion → Bus Reroute ─────────────────────────

class TrafficCongestionRerouteRule(SyncRule):
    """
    When road congestion near the hub is high, suggest rerouting
    or short-looping feeder buses to avoid delays.
    """

    @property
    def rule_id(self) -> str:
        return "RULE_TRAFFIC_REROUTE"

    @property
    def description(self) -> str:
        return (
            "When road congestion exceeds "
            f"{settings.ENGINE_TRAFFIC_CONGESTION_THRESHOLD}, "
            "suggest rerouting feeder buses."
        )

    def evaluate(self, ctx: HubContext) -> list[ProposedAction]:
        actions = []
        threshold = settings.ENGINE_TRAFFIC_CONGESTION_THRESHOLD

        congested_segments = [
            s for s in ctx.traffic_segments
            if s.congestion_level >= threshold
        ]

        if not congested_segments:
            return actions

        # Suggest short-loop for buses approaching congested segments
        for bus in ctx.available_buses:
            if bus.eta_to_hub_minutes and bus.eta_to_hub_minutes > 5:
                actions.append(ProposedAction(
                    action_type="short_loop_bus",
                    impact="medium",
                    target_entity_type="bus",
                    target_entity_id=bus.id,
                    parameters={
                        "congested_segments": [s.segment_id for s in congested_segments],
                        "suggested_action": "short_loop_to_hub",
                    },
                    reason=(
                        f"High congestion ({congested_segments[0].congestion_level:.0%}) "
                        f"on {congested_segments[0].segment_name or congested_segments[0].segment_id}. "
                        f"Suggesting bus {bus.bus_number} short-loop to hub, "
                        f"bypassing congested segments."
                    ),
                    rule_id=self.rule_id,
                    confidence=0.7,
                    trigger_data={
                        "bus_number": bus.bus_number,
                        "congestion": congested_segments[0].congestion_level,
                    },
                ))

        return actions


# ── Rule: Combined Delay + Crowd → Operator Alert ──────────────────

class CombinedStressRule(SyncRule):
    """
    When multiple stress indicators fire simultaneously (delayed trains +
    high crowd + traffic), escalate to operator with comprehensive alert.
    """

    @property
    def rule_id(self) -> str:
        return "RULE_COMBINED_STRESS"

    @property
    def description(self) -> str:
        return (
            "Escalate to operator when multiple stress indicators "
            "fire simultaneously."
        )

    def evaluate(self, ctx: HubContext) -> list[ProposedAction]:
        actions = []

        stress_factors = []
        if ctx.max_train_delay >= settings.ENGINE_TRAIN_DELAY_TRIGGER_MINUTES:
            stress_factors.append(
                f"train delay ({ctx.max_train_delay} min)"
            )
        if ctx.max_crowd_density >= settings.ENGINE_CROWD_WARNING_THRESHOLD:
            stress_factors.append(
                f"crowd density ({ctx.max_crowd_density:.0%})"
            )
        if ctx.max_congestion >= settings.ENGINE_TRAFFIC_CONGESTION_THRESHOLD:
            stress_factors.append(
                f"traffic congestion ({ctx.max_congestion:.0%})"
            )
        if ctx.has_incidents:
            stress_factors.append("road incident reported")

        # Only fire if 2+ stress factors present
        if len(stress_factors) >= 2:
            actions.append(ProposedAction(
                action_type="operator_alert",
                impact="critical" if len(stress_factors) >= 3 else "high",
                reason=(
                    f"Multiple stress indicators detected: "
                    f"{'; '.join(stress_factors)}. "
                    f"Hub is experiencing compound disruption. "
                    f"Operator review and coordinated response recommended."
                ),
                rule_id=self.rule_id,
                confidence=0.9,
                trigger_data={
                    "stress_factors": stress_factors,
                    "train_delay_max": ctx.max_train_delay,
                    "crowd_density_max": ctx.max_crowd_density,
                    "congestion_max": ctx.max_congestion,
                },
            ))

        return actions


# ── Rule: Crowdsource Corroboration → ETA Update ──────────────────

class CrowdsourceETARule(SyncRule):
    """
    When corroborated crowdsource reports indicate delays beyond what
    official feeds show, update passenger ETAs.
    """

    @property
    def rule_id(self) -> str:
        return "RULE_CROWDSOURCE_ETA"

    @property
    def description(self) -> str:
        return (
            "Update ETAs when corroborated crowd reports indicate "
            "delays not reflected in official feeds."
        )

    def evaluate(self, ctx: HubContext) -> list[ProposedAction]:
        actions = []

        delay_reports = [
            r for r in ctx.corroborated_reports
            if r.category == "delay" and r.estimated_delay_minutes
        ]

        if not delay_reports:
            return actions

        # Weighted average of reported delays
        total_weight = sum(r.trust_weight for r in delay_reports)
        if total_weight == 0:
            return actions

        weighted_delay = sum(
            r.estimated_delay_minutes * r.trust_weight
            for r in delay_reports
        ) / total_weight

        if weighted_delay >= 5:  # Only act on significant reported delays
            actions.append(ProposedAction(
                action_type="update_eta",
                impact="medium",
                parameters={
                    "additional_delay_minutes": round(weighted_delay),
                    "source": "crowdsource",
                    "report_count": len(delay_reports),
                },
                reason=(
                    f"{len(delay_reports)} corroborated crowd reports indicate "
                    f"~{weighted_delay:.0f} min additional delay not reflected in "
                    f"official feeds. Updating passenger ETAs accordingly."
                ),
                rule_id=self.rule_id,
                confidence=min(0.8, 0.3 + len(delay_reports) * 0.1),
                trigger_data={
                    "report_count": len(delay_reports),
                    "weighted_delay": round(weighted_delay, 1),
                },
            ))

        return actions


# ── Rule Registry ──────────────────────────────────────────────────

ALL_RULES: list[SyncRule] = [
    TrainDelayBusHoldRule(),
    CrowdCriticalRule(),
    TrafficCongestionRerouteRule(),
    CombinedStressRule(),
    CrowdsourceETARule(),
]
