"""
Hub State Context: the unified data structure the decision engine evaluates against.
Aggregates all real-time data into a single evaluatable state.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class TrainContext:
    id: str
    train_number: str
    status: str
    delay_minutes: int
    scheduled_arrival: datetime
    estimated_arrival: Optional[datetime]
    passenger_load: Optional[float]
    platform: Optional[str]


@dataclass
class BusContext:
    id: str
    bus_number: str
    route_id: str
    status: str
    eta_to_hub_minutes: Optional[float]
    is_held: bool
    passenger_count: int
    capacity: int
    latitude: Optional[float]
    longitude: Optional[float]


@dataclass
class CrowdContext:
    zone: str
    density: float
    level: str
    estimated_count: Optional[int]
    capacity: Optional[int]


@dataclass
class TrafficContext:
    segment_id: str
    segment_name: Optional[str]
    direction: Optional[str]
    congestion_level: float
    average_speed_kmh: Optional[float]
    incident_reported: bool


@dataclass
class CrowdReportContext:
    category: str
    severity: int
    zone: Optional[str]
    corroborated: bool
    trust_weight: float
    estimated_delay_minutes: Optional[int]
    estimated_crowd_level: Optional[str]


@dataclass
class HubContext:
    """Complete hub state for decision engine evaluation."""
    hub_id: str
    timestamp: datetime

    # Raw data
    trains: list[TrainContext] = field(default_factory=list)
    buses: list[BusContext] = field(default_factory=list)
    crowd_zones: list[CrowdContext] = field(default_factory=list)
    traffic_segments: list[TrafficContext] = field(default_factory=list)
    crowd_reports: list[CrowdReportContext] = field(default_factory=list)

    # Computed aggregates
    @property
    def delayed_trains(self) -> list[TrainContext]:
        return [t for t in self.trains if t.delay_minutes > 0]

    @property
    def max_train_delay(self) -> int:
        delays = [t.delay_minutes for t in self.trains]
        return max(delays) if delays else 0

    @property
    def avg_train_delay(self) -> float:
        delayed = self.delayed_trains
        if not delayed:
            return 0.0
        return sum(t.delay_minutes for t in delayed) / len(delayed)

    @property
    def available_buses(self) -> list[BusContext]:
        return [b for b in self.buses if not b.is_held and b.status != "out_of_service"]

    @property
    def held_buses(self) -> list[BusContext]:
        return [b for b in self.buses if b.is_held]

    @property
    def avg_crowd_density(self) -> float:
        if not self.crowd_zones:
            return 0.0
        return sum(z.density for z in self.crowd_zones) / len(self.crowd_zones)

    @property
    def max_crowd_density(self) -> float:
        if not self.crowd_zones:
            return 0.0
        return max(z.density for z in self.crowd_zones)

    @property
    def critical_zones(self) -> list[CrowdContext]:
        return [z for z in self.crowd_zones if z.level == "critical"]

    @property
    def avg_congestion(self) -> float:
        if not self.traffic_segments:
            return 0.0
        return sum(s.congestion_level for s in self.traffic_segments) / len(self.traffic_segments)

    @property
    def max_congestion(self) -> float:
        if not self.traffic_segments:
            return 0.0
        return max(s.congestion_level for s in self.traffic_segments)

    @property
    def has_incidents(self) -> bool:
        return any(s.incident_reported for s in self.traffic_segments)

    @property
    def corroborated_reports(self) -> list[CrowdReportContext]:
        return [r for r in self.crowd_reports if r.corroborated]
