"""
SQLAlchemy ORM Models for UTSP.
All transport domain entities in a single module for clarity.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, Text,
    ForeignKey, Enum as SAEnum, Index, JSON, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship
from app.core.database import Base
import enum


def utcnow():
    return datetime.now(timezone.utc)


def gen_uuid():
    return str(uuid.uuid4())


# ── Enums ──────────────────────────────────────────────────────────

class TrainStatus(str, enum.Enum):
    ON_TIME = "on_time"
    DELAYED = "delayed"
    CANCELLED = "cancelled"
    ARRIVED = "arrived"
    DEPARTED = "departed"


class BusStatus(str, enum.Enum):
    EN_ROUTE = "en_route"
    AT_STOP = "at_stop"
    HELD = "held"
    REROUTED = "rerouted"
    OUT_OF_SERVICE = "out_of_service"


class CrowdLevel(str, enum.Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ActionType(str, enum.Enum):
    HOLD_BUS = "hold_bus"
    RELEASE_BUS = "release_bus"
    REROUTE_BUS = "reroute_bus"
    SHORT_LOOP_BUS = "short_loop_bus"
    SIGNAL_PRIORITY = "signal_priority"
    UPDATE_ETA = "update_eta"
    CROWD_ADVISORY = "crowd_advisory"
    OPERATOR_ALERT = "operator_alert"


class ActionStatus(str, enum.Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ActionImpact(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UserRole(str, enum.Enum):
    OPERATOR = "operator"
    SUPERVISOR = "supervisor"
    PASSENGER = "passenger"
    SYSTEM = "system"


class ReportCategory(str, enum.Enum):
    CROWD = "crowd"
    DELAY = "delay"
    SAFETY = "safety"
    ACCESSIBILITY = "accessibility"
    OTHER = "other"


# ── Users ──────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), nullable=False, default=UserRole.PASSENGER)
    is_active = Column(Boolean, default=True)
    trust_score = Column(Float, default=1.0)  # For crowdsource scoring
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    reports = relationship("CrowdReport", back_populates="reporter")


# ── Train / Metro ─────────────────────────────────────────────────

class Train(Base):
    __tablename__ = "trains"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    train_number = Column(String(20), nullable=False, index=True)
    line_name = Column(String(100))
    origin = Column(String(200))
    destination = Column(String(200))
    scheduled_arrival = Column(DateTime(timezone=True), nullable=False)
    estimated_arrival = Column(DateTime(timezone=True))
    actual_arrival = Column(DateTime(timezone=True))
    delay_minutes = Column(Integer, default=0)
    status = Column(SAEnum(TrainStatus), default=TrainStatus.ON_TIME)
    platform = Column(String(10))
    passenger_load = Column(Float)  # 0.0 to 1.0
    hub_id = Column(String(50), nullable=False, index=True)
    source_feed = Column(String(50))  # api | simulator | manual
    last_updated = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_train_hub_scheduled", "hub_id", "scheduled_arrival"),
    )


# ── Bus / Feeder ──────────────────────────────────────────────────

class Bus(Base):
    __tablename__ = "buses"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    bus_number = Column(String(20), nullable=False, index=True)
    route_id = Column(String(50), nullable=False)
    route_name = Column(String(200))
    status = Column(SAEnum(BusStatus), default=BusStatus.EN_ROUTE)
    latitude = Column(Float)
    longitude = Column(Float)
    heading = Column(Float)  # degrees
    speed_kmh = Column(Float)
    current_stop = Column(String(200))
    next_stop = Column(String(200))
    eta_to_hub_minutes = Column(Float)
    scheduled_departure = Column(DateTime(timezone=True))
    passenger_count = Column(Integer, default=0)
    capacity = Column(Integer, default=50)
    is_held = Column(Boolean, default=False)
    hold_until = Column(DateTime(timezone=True))
    hold_reason = Column(Text)
    hub_id = Column(String(50), nullable=False, index=True)
    last_updated = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_bus_hub_route", "hub_id", "route_id"),
    )


# ── Bus Telemetry (Time-Series) ───────────────────────────────────

class BusTelemetry(Base):
    __tablename__ = "bus_telemetry"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    bus_id = Column(String(36), ForeignKey("buses.id"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float)
    heading = Column(Float)
    passenger_count = Column(Integer)

    __table_args__ = (
        Index("ix_telemetry_bus_time", "bus_id", "timestamp"),
    )


# ── Station Crowd ─────────────────────────────────────────────────

class StationCrowd(Base):
    __tablename__ = "station_crowd"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hub_id = Column(String(50), nullable=False, index=True)
    zone = Column(String(50))  # platform, concourse, exit_a, exit_b
    density = Column(Float, nullable=False)  # 0.0 to 1.0
    level = Column(SAEnum(CrowdLevel), nullable=False)
    estimated_count = Column(Integer)
    capacity = Column(Integer)
    source = Column(String(50))  # sensor | camera | manual | crowdsource
    timestamp = Column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_crowd_hub_time", "hub_id", "timestamp"),
    )


# ── Road Traffic ──────────────────────────────────────────────────

class RoadTraffic(Base):
    __tablename__ = "road_traffic"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hub_id = Column(String(50), nullable=False, index=True)
    segment_id = Column(String(50), nullable=False)
    segment_name = Column(String(200))
    direction = Column(String(20))  # inbound | outbound
    congestion_level = Column(Float)  # 0.0 to 1.0
    average_speed_kmh = Column(Float)
    free_flow_speed_kmh = Column(Float)
    travel_time_seconds = Column(Integer)
    free_flow_travel_time_seconds = Column(Integer)
    incident_reported = Column(Boolean, default=False)
    source = Column(String(50))  # api | sensor | simulator
    timestamp = Column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_traffic_hub_segment", "hub_id", "segment_id", "timestamp"),
    )


# ── Crowdsourced Reports ──────────────────────────────────────────

class CrowdReport(Base):
    __tablename__ = "crowd_reports"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    reporter_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    hub_id = Column(String(50), nullable=False, index=True)
    category = Column(SAEnum(ReportCategory), nullable=False)
    severity = Column(Integer, nullable=False)  # 1-5
    description = Column(Text)
    zone = Column(String(50))
    estimated_delay_minutes = Column(Integer)
    estimated_crowd_level = Column(SAEnum(CrowdLevel))
    latitude = Column(Float)
    longitude = Column(Float)
    trust_weight = Column(Float, default=1.0)  # Computed from reporter trust
    corroborated = Column(Boolean, default=False)
    corroboration_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=utcnow)

    reporter = relationship("User", back_populates="reports")

    __table_args__ = (
        Index("ix_report_hub_active", "hub_id", "is_active", "created_at"),
    )


# ── Synchronization Actions ───────────────────────────────────────

class SyncAction(Base):
    __tablename__ = "sync_actions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hub_id = Column(String(50), nullable=False, index=True)
    action_type = Column(SAEnum(ActionType), nullable=False)
    impact = Column(SAEnum(ActionImpact), nullable=False)
    status = Column(SAEnum(ActionStatus), default=ActionStatus.PROPOSED)
    target_entity_type = Column(String(50))  # bus | train | signal | advisory
    target_entity_id = Column(String(50))
    parameters = Column(JSON)  # Action-specific params
    reason = Column(Text, nullable=False)  # Human-readable explanation
    rule_id = Column(String(50))  # Which rule triggered this
    confidence = Column(Float)  # 0.0 to 1.0
    trigger_data = Column(JSON)  # Snapshot of data that triggered action
    approved_by = Column(String(36), ForeignKey("users.id"))
    executed_at = Column(DateTime(timezone=True))
    expires_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    __table_args__ = (
        Index("ix_action_hub_status", "hub_id", "status"),
        Index("ix_action_created", "created_at"),
    )


# ── Hub State Snapshot (materialized for fast reads) ───────────────

class HubStateSnapshot(Base):
    __tablename__ = "hub_state_snapshots"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hub_id = Column(String(50), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    # Aggregated state
    train_count_expected = Column(Integer, default=0)
    train_count_delayed = Column(Integer, default=0)
    avg_train_delay_minutes = Column(Float, default=0.0)
    max_train_delay_minutes = Column(Float, default=0.0)

    bus_count_active = Column(Integer, default=0)
    bus_count_held = Column(Integer, default=0)
    avg_bus_eta_minutes = Column(Float, default=0.0)

    crowd_density_avg = Column(Float, default=0.0)
    crowd_density_max = Column(Float, default=0.0)
    crowd_level = Column(SAEnum(CrowdLevel), default=CrowdLevel.LOW)

    traffic_congestion_avg = Column(Float, default=0.0)
    traffic_congestion_max = Column(Float, default=0.0)

    active_reports_count = Column(Integer, default=0)
    active_actions_count = Column(Integer, default=0)

    state_hash = Column(String(64))  # For change detection

    __table_args__ = (
        Index("ix_snapshot_hub_time", "hub_id", "timestamp"),
    )


# ── Audit Log ─────────────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_log"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36))
    action = Column(String(100), nullable=False)
    entity_type = Column(String(50))
    entity_id = Column(String(36))
    details = Column(JSON)
    ip_address = Column(String(45))
    timestamp = Column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (
        Index("ix_audit_timestamp", "timestamp"),
        Index("ix_audit_user", "user_id", "timestamp"),
    )
