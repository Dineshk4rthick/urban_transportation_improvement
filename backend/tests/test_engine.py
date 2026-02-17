"""
Decision engine unit tests – rules, constraint solver, and full evaluation.
"""
import pytest
from datetime import datetime, timedelta

from app.engine.hub_context import (
    HubContext, TrainContext, BusContext, CrowdContext, TrafficContext,
)
from app.engine.rules.sync_rules import (
    TrainDelayBusHoldRule,
    CrowdCriticalRule,
    TrafficCongestionRerouteRule,
    CombinedStressRule,
)
from app.engine.constraint_solver import ConstraintSolver


def _make_context(
    trains=None, buses=None, crowd=None, traffic=None,
):
    return HubContext(
        timestamp=datetime.utcnow(),
        trains=trains or [],
        buses=buses or [],
        crowd=crowd or [],
        traffic=traffic or [],
        crowd_reports=[],
    )


def test_train_delay_rule_fires():
    ctx = _make_context(
        trains=[
            TrainContext(
                train_id="T1", line="Blue", direction="N",
                scheduled_arrival=datetime.utcnow() + timedelta(minutes=10),
                estimated_arrival=datetime.utcnow() + timedelta(minutes=15),
                delay_minutes=5, status="delayed", passenger_load=0.5,
            ),
        ],
        buses=[
            BusContext(
                bus_id="B1", route_id="R1", status="running",
                latitude=13.08, longitude=80.27,
                passenger_count=20, capacity=50,
            ),
            BusContext(
                bus_id="B2", route_id="R2", status="running",
                latitude=13.08, longitude=80.27,
                passenger_count=25, capacity=50,
            ),
        ],
    )
    rule = TrainDelayBusHoldRule()
    actions = rule.evaluate(ctx)
    assert len(actions) > 0
    assert any("hold" in a.action_type for a in actions)


def test_train_delay_rule_does_not_fire_on_time():
    ctx = _make_context(
        trains=[
            TrainContext(
                train_id="T1", line="Blue", direction="N",
                scheduled_arrival=datetime.utcnow() + timedelta(minutes=10),
                estimated_arrival=datetime.utcnow() + timedelta(minutes=10),
                delay_minutes=0, status="on_time", passenger_load=0.5,
            ),
        ],
        buses=[
            BusContext(bus_id="B1", route_id="R1", status="running",
                       latitude=13.08, longitude=80.27, passenger_count=20, capacity=50),
        ],
    )
    rule = TrainDelayBusHoldRule()
    actions = rule.evaluate(ctx)
    assert len(actions) == 0


def test_crowd_critical_rule():
    ctx = _make_context(
        crowd=[
            CrowdContext(zone_id="platform_1", density=0.9, headcount=300, crowd_level="critical"),
        ],
    )
    rule = CrowdCriticalRule()
    actions = rule.evaluate(ctx)
    assert len(actions) > 0
    assert any("crowd" in a.action_type for a in actions)


def test_traffic_congestion_rule():
    ctx = _make_context(
        traffic=[
            TrafficContext(segment_id="anna_salai", congestion_index=0.82, avg_speed_kmh=12.0, incident_active=False),
        ],
        buses=[
            BusContext(bus_id="B1", route_id="anna_salai_route", status="running",
                       latitude=13.08, longitude=80.27, passenger_count=20, capacity=50),
        ],
    )
    rule = TrafficCongestionRerouteRule()
    actions = rule.evaluate(ctx)
    assert len(actions) > 0


def test_combined_stress_rule():
    ctx = _make_context(
        trains=[
            TrainContext(
                train_id="T1", line="Blue", direction="N",
                scheduled_arrival=datetime.utcnow() + timedelta(minutes=10),
                estimated_arrival=datetime.utcnow() + timedelta(minutes=15),
                delay_minutes=5, status="delayed", passenger_load=0.5,
            ),
        ],
        crowd=[
            CrowdContext(zone_id="platform_1", density=0.9, headcount=300, crowd_level="critical"),
        ],
        traffic=[
            TrafficContext(segment_id="road_1", congestion_index=0.8, avg_speed_kmh=15.0, incident_active=False),
        ],
    )
    rule = CombinedStressRule()
    actions = rule.evaluate(ctx)
    # Should fire because 3 stress factors present
    assert len(actions) > 0


def test_constraint_solver_dedup():
    from app.engine.rules.sync_rules import ProposedAction
    solver = ConstraintSolver()
    actions = [
        ProposedAction(action_type="bus_hold", target_id="B1", reason="r1", confidence=0.9,
                       impact="high", rule_id="rule_a", trigger_data={}),
        ProposedAction(action_type="bus_hold", target_id="B1", reason="r2", confidence=0.7,
                       impact="medium", rule_id="rule_b", trigger_data={}),
    ]
    result = solver.solve(actions, _make_context())
    # Should deduplicate to 1 action for B1 bus_hold
    bus_hold_b1 = [a for a in result if a.target_id == "B1" and a.action_type == "bus_hold"]
    assert len(bus_hold_b1) == 1
    assert bus_hold_b1[0].confidence == 0.9  # higher confidence kept
