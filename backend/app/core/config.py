"""
UTSP Core Configuration
Centralized configuration via environment variables with validation.
"""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = "UTSP"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"  # development | staging | production
    LOG_LEVEL: str = "INFO"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://utsp:utsp_secret@localhost:5432/utsp"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_ECHO: bool = False

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_STREAM_MAX_LEN: int = 10000
    REDIS_CONSUMER_GROUP: str = "utsp_consumers"

    # Auth / JWT
    SECRET_KEY: str = "CHANGE-THIS-IN-PRODUCTION-USE-OPENSSL-RAND-HEX-32"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Hub Configuration
    HUB_ID: str = "hub-central-01"
    HUB_NAME: str = "Central Station Hub"
    HUB_LATITUDE: float = 13.0827
    HUB_LONGITUDE: float = 80.2707
    HUB_TIMEZONE: str = "Asia/Kolkata"

    # Decision Engine
    ENGINE_EVALUATION_INTERVAL_SECONDS: int = 10
    ENGINE_BUS_HOLD_MAX_MINUTES: int = 8
    ENGINE_CROWD_CRITICAL_THRESHOLD: float = 0.85
    ENGINE_CROWD_WARNING_THRESHOLD: float = 0.65
    ENGINE_TRAFFIC_CONGESTION_THRESHOLD: float = 0.75
    ENGINE_TRAIN_DELAY_TRIGGER_MINUTES: int = 3
    ENGINE_ACTION_APPROVAL_REQUIRED_IMPACT: str = "high"

    # Crowdsource
    CROWD_REPORT_RATE_LIMIT_PER_MINUTE: int = 5
    CROWD_REPORT_CORROBORATION_THRESHOLD: int = 3
    CROWD_REPORT_TRUST_DECAY_HOURS: int = 24
    CROWD_REPORT_MIN_TRUST_SCORE: float = 0.2

    # External APIs (optional integrations)
    TRAIN_API_URL: Optional[str] = None
    TRAIN_API_KEY: Optional[str] = None
    TRAFFIC_API_URL: Optional[str] = None
    TRAFFIC_API_KEY: Optional[str] = None
    MAPS_TILE_URL: str = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:3001"

    # Prometheus
    METRICS_ENABLED: bool = True
    METRICS_PATH: str = "/metrics"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
