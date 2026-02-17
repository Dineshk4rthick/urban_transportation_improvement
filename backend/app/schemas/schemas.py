"""
Pydantic schemas for all UTSP API request/response contracts.
Strict validation with explicit field constraints.
"""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field, field_validator
from enum import Enum


# ── Shared Enums (mirrored from models for API layer) ─────────────

class TrainStatusEnum(str, Enum):
    ON_TIME = "on_time"
    DELAYED = "delayed"
    CANCELLED = "cancelled"
    ARRIVED = "arrived"
    DEPARTED = "departed"


class BusStatusEnum(str, Enum):
    EN_ROUTE = "en_route"
    AT_STOP = "at_stop"
    HELD = "held"
    REROUTED = "rerouted"
    OUT_OF_SERVICE = "out_of_service"


class CrowdLevelEnum(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ActionTypeEnum(str, Enum):
    HOLD_BUS = "hold_bus"
    RELEASE_BUS = "release_bus"
    REROUTE_BUS = "reroute_bus"
    SHORT_LOOP_BUS = "short_loop_bus"
    SIGNAL_PRIORITY = "signal_priority"
    UPDATE_ETA = "update_eta"
    CROWD_ADVISORY = "crowd_advisory"
    OPERATOR_ALERT = "operator_alert"


class ActionStatusEnum(str, Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ActionImpactEnum(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UserRoleEnum(str, Enum):
    OPERATOR = "operator"
    SUPERVISOR = "supervisor"
    PASSENGER = "passenger"
    SYSTEM = "system"


class ReportCategoryEnum(str, Enum):
    CROWD = "crowd"
    DELAY = "delay"
    SAFETY = "safety"
    ACCESSIBILITY = "accessibility"
    OTHER = "other"


# ── Auth Schemas ───────────────────────────────────────────────────

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=6)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    role: str


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=6)
    role: UserRoleEnum = UserRoleEnum.PASSENGER


class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    role: UserRoleEnum
    is_active: bool
    trust_score: float
    created_at: datetime

    class Config:
        from_attributes = True


# ── Train Schemas ──────────────────────────────────────────────────

class TrainUpdate(BaseModel):
    train_number: str = Field(..., max_length=20)
    line_name: Optional[str] = None
    origin: Optional[str] = None
    destination: Optional[str] = None
    scheduled_arrival: datetime
    estimated_arrival: Optional[datetime] = None
    delay_minutes: int = Field(default=0, ge=0)
    status: TrainStatusEnum = TrainStatusEnum.ON_TIME
    platform: Optional[str] = None
    passenger_load: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    source_feed: str = "api"


class TrainResponse(BaseModel):
    id: str
    train_number: str
    line_name: Optional[str]
    origin: Optional[str]
    destination: Optional[str]
    scheduled_arrival: datetime
    estimated_arrival: Optional[datetime]
    actual_arrival: Optional[datetime]
    delay_minutes: int
    status: TrainStatusEnum
    platform: Optional[str]
    passenger_load: Optional[float]
    hub_id: str
    last_updated: datetime

    class Config:
        from_attributes = True


# ── Bus Schemas ────────────────────────────────────────────────────

class BusUpdate(BaseModel):
    bus_number: str = Field(..., max_length=20)
    route_id: str = Field(..., max_length=50)
    route_name: Optional[str] = None
    status: BusStatusEnum = BusStatusEnum.EN_ROUTE
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    heading: Optional[float] = Field(default=None, ge=0, le=360)
    speed_kmh: Optional[float] = Field(default=None, ge=0)
    current_stop: Optional[str] = None
    next_stop: Optional[str] = None
    eta_to_hub_minutes: Optional[float] = Field(default=None, ge=0)
    scheduled_departure: Optional[datetime] = None
    passenger_count: int = Field(default=0, ge=0)
    capacity: int = Field(default=50, ge=1)


class BusResponse(BaseModel):
    id: str
    bus_number: str
    route_id: str
    route_name: Optional[str]
    status: BusStatusEnum
    latitude: Optional[float]
    longitude: Optional[float]
    heading: Optional[float]
    speed_kmh: Optional[float]
    current_stop: Optional[str]
    next_stop: Optional[str]
    eta_to_hub_minutes: Optional[float]
    scheduled_departure: Optional[datetime]
    passenger_count: int
    capacity: int
    is_held: bool
    hold_until: Optional[datetime]
    hold_reason: Optional[str]
    hub_id: str
    last_updated: datetime

    class Config:
        from_attributes = True


class BusHoldRequest(BaseModel):
    bus_id: str
    hold_minutes: int = Field(..., ge=1, le=15)
    reason: str = Field(..., min_length=5)


# ── Crowd Schemas ──────────────────────────────────────────────────

class CrowdUpdate(BaseModel):
    zone: str = Field(..., max_length=50)
    density: float = Field(..., ge=0.0, le=1.0)
    estimated_count: Optional[int] = Field(default=None, ge=0)
    capacity: Optional[int] = Field(default=None, ge=1)
    source: str = "sensor"


class CrowdResponse(BaseModel):
    id: str
    hub_id: str
    zone: Optional[str]
    density: float
    level: CrowdLevelEnum
    estimated_count: Optional[int]
    capacity: Optional[int]
    source: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# ── Traffic Schemas ────────────────────────────────────────────────

class TrafficUpdate(BaseModel):
    segment_id: str = Field(..., max_length=50)
    segment_name: Optional[str] = None
    direction: Optional[str] = None
    congestion_level: float = Field(..., ge=0.0, le=1.0)
    average_speed_kmh: Optional[float] = Field(default=None, ge=0)
    free_flow_speed_kmh: Optional[float] = Field(default=None, ge=0)
    travel_time_seconds: Optional[int] = Field(default=None, ge=0)
    free_flow_travel_time_seconds: Optional[int] = Field(default=None, ge=0)
    incident_reported: bool = False
    source: str = "api"


class TrafficResponse(BaseModel):
    id: str
    hub_id: str
    segment_id: str
    segment_name: Optional[str]
    direction: Optional[str]
    congestion_level: float
    average_speed_kmh: Optional[float]
    free_flow_speed_kmh: Optional[float]
    travel_time_seconds: Optional[int]
    free_flow_travel_time_seconds: Optional[int]
    incident_reported: bool
    source: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


# ── Crowd Report Schemas ──────────────────────────────────────────

class CrowdReportCreate(BaseModel):
    category: ReportCategoryEnum
    severity: int = Field(..., ge=1, le=5)
    description: Optional[str] = Field(default=None, max_length=500)
    zone: Optional[str] = Field(default=None, max_length=50)
    estimated_delay_minutes: Optional[int] = Field(default=None, ge=0, le=120)
    estimated_crowd_level: Optional[CrowdLevelEnum] = None
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, v):
        if not 1 <= v <= 5:
            raise ValueError("Severity must be between 1 and 5")
        return v


class CrowdReportResponse(BaseModel):
    id: str
    reporter_id: str
    hub_id: str
    category: ReportCategoryEnum
    severity: int
    description: Optional[str]
    zone: Optional[str]
    estimated_delay_minutes: Optional[int]
    estimated_crowd_level: Optional[CrowdLevelEnum]
    trust_weight: float
    corroborated: bool
    corroboration_count: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ── Action Schemas ─────────────────────────────────────────────────

class ActionCreate(BaseModel):
    action_type: ActionTypeEnum
    impact: ActionImpactEnum
    target_entity_type: Optional[str] = None
    target_entity_id: Optional[str] = None
    parameters: Optional[dict] = None
    reason: str = Field(..., min_length=10)
    rule_id: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    trigger_data: Optional[dict] = None


class ActionResponse(BaseModel):
    id: str
    hub_id: str
    action_type: ActionTypeEnum
    impact: ActionImpactEnum
    status: ActionStatusEnum
    target_entity_type: Optional[str]
    target_entity_id: Optional[str]
    parameters: Optional[dict]
    reason: str
    rule_id: Optional[str]
    confidence: Optional[float]
    trigger_data: Optional[dict]
    approved_by: Optional[str]
    executed_at: Optional[datetime]
    expires_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ActionApproval(BaseModel):
    approved: bool
    comment: Optional[str] = None


# ── Hub State Schemas ──────────────────────────────────────────────

class HubStateResponse(BaseModel):
    hub_id: str
    timestamp: datetime
    trains: list[TrainResponse]
    buses: list[BusResponse]
    crowd: list[CrowdResponse]
    traffic: list[TrafficResponse]
    active_actions: list[ActionResponse]
    active_reports: list[CrowdReportResponse]
    summary: "HubSummary"


class HubSummary(BaseModel):
    train_count_expected: int = 0
    train_count_delayed: int = 0
    avg_train_delay_minutes: float = 0.0
    max_train_delay_minutes: float = 0.0
    bus_count_active: int = 0
    bus_count_held: int = 0
    avg_bus_eta_minutes: float = 0.0
    crowd_density_avg: float = 0.0
    crowd_density_max: float = 0.0
    crowd_level: CrowdLevelEnum = CrowdLevelEnum.LOW
    traffic_congestion_avg: float = 0.0
    traffic_congestion_max: float = 0.0
    active_reports_count: int = 0
    active_actions_count: int = 0
    sync_status: str = "normal"  # normal | alert | critical


# ── Passenger-Facing Schemas ──────────────────────────────────────

class PassengerETAResponse(BaseModel):
    hub_id: str
    trains: list["PassengerTrainInfo"]
    buses: list["PassengerBusInfo"]
    crowd_level: CrowdLevelEnum
    advisories: list[str]
    updated_at: datetime


class PassengerTrainInfo(BaseModel):
    train_number: str
    line_name: Optional[str]
    destination: Optional[str]
    platform: Optional[str]
    scheduled_arrival: datetime
    estimated_arrival: Optional[datetime]
    delay_minutes: int
    status: TrainStatusEnum


class PassengerBusInfo(BaseModel):
    bus_number: str
    route_name: Optional[str]
    eta_minutes: Optional[float]
    status: BusStatusEnum
    is_held: bool
    crowd_level: str


# ── WebSocket Messages ────────────────────────────────────────────

class WSMessage(BaseModel):
    type: str  # hub_state | action_update | alert | heartbeat
    data: Any
    timestamp: datetime


# Rebuild forward refs
HubStateResponse.model_rebuild()
PassengerETAResponse.model_rebuild()
