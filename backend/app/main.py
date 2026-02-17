"""
UTSP Main Application Entry Point
Urban Transport Synchronization Platform

Production-grade FastAPI application with:
- REST API endpoints
- WebSocket real-time updates
- Background decision engine
- Event pipeline
- Prometheus metrics
- Structured logging
"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

from app.core.config import settings
from app.core.database import init_db, close_db
from app.core.redis import get_redis, close_redis
from app.api.v1.router import api_router
from app.middleware.logging_middleware import RequestLoggingMiddleware
from app.middleware.metrics import MetricsMiddleware
from app.events.event_pipeline import event_pipeline
from app.engine.decision_engine import DecisionEngine
from app.services.bus_service import BusService
from app.services.action_service import ActionService
from app.crowdsource.crowdsource_service import CrowdsourceService
from app.events.websocket_manager import ws_manager
from app.core.database import async_session_factory

import structlog
import logging

# ── Structured Logging Setup ─────────────────────────────────────

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.dev.ConsoleRenderer()
        if settings.DEBUG
        else structlog.processors.JSONRenderer(),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(
        logging.getLevelName(settings.LOG_LEVEL.upper())
    ),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger(__name__)


# ── Background Tasks ─────────────────────────────────────────────

async def decision_engine_loop():
    """Periodic decision engine evaluation."""
    interval = settings.ENGINE_EVALUATION_INTERVAL_SECONDS
    logger.info("decision_engine_started", interval=interval)

    while True:
        try:
            async with async_session_factory() as session:
                engine = DecisionEngine(session)
                actions = await engine.evaluate()
                if actions:
                    # Broadcast to WebSocket
                    await ws_manager.broadcast("operator", {
                        "type": "engine_evaluation",
                        "actions_count": len(actions),
                    })
                await session.commit()
        except Exception as e:
            logger.error("decision_engine_error", error=str(e))

        await asyncio.sleep(interval)


async def maintenance_loop():
    """Periodic maintenance: expire holds, expire actions, expire reports."""
    logger.info("maintenance_loop_started")

    while True:
        try:
            async with async_session_factory() as session:
                bus_svc = BusService(session)
                action_svc = ActionService(session)
                crowd_svc = CrowdsourceService(session)

                expired_holds = await bus_svc.release_expired_holds()
                expired_actions = await action_svc.expire_old_actions()
                expired_reports = await crowd_svc.expire_old_reports()

                await session.commit()

                if expired_holds or expired_actions or expired_reports:
                    logger.info(
                        "maintenance_completed",
                        expired_holds=len(expired_holds),
                        expired_actions=len(expired_actions),
                        expired_reports=expired_reports,
                    )
        except Exception as e:
            logger.error("maintenance_error", error=str(e))

        await asyncio.sleep(30)  # Every 30 seconds


async def hub_state_broadcaster():
    """Periodically broadcast hub state to connected clients."""
    from app.services.hub_state_service import HubStateService

    logger.info("hub_state_broadcaster_started")

    while True:
        try:
            async with async_session_factory() as session:
                svc = HubStateService(session)
                state = await svc.get_full_state()
                state_data = state.model_dump(mode="json")

                # Broadcast to operator WS
                await ws_manager.broadcast_hub_state(state_data)

                # Broadcast filtered to passenger WS
                await ws_manager.broadcast_passenger_update({
                    "hub_id": state.hub_id,
                    "summary": state.summary.model_dump(),
                    "train_count": len(state.trains),
                    "bus_count": len(state.buses),
                })
        except Exception as e:
            logger.error("hub_state_broadcast_error", error=str(e))

        await asyncio.sleep(5)  # Every 5 seconds


# ── Application Lifecycle ────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown."""
    logger.info(
        "utsp_starting",
        environment=settings.ENVIRONMENT,
        hub_id=settings.HUB_ID,
        hub_name=settings.HUB_NAME,
    )

    # Startup
    await init_db()
    await get_redis()
    await event_pipeline.initialize()

    # Seed default system user
    await _seed_system_user()

    # Start background tasks
    tasks = [
        asyncio.create_task(decision_engine_loop()),
        asyncio.create_task(maintenance_loop()),
        asyncio.create_task(hub_state_broadcaster()),
    ]

    logger.info("utsp_started", background_tasks=len(tasks))

    yield

    # Shutdown
    for task in tasks:
        task.cancel()

    await close_redis()
    await close_db()
    logger.info("utsp_stopped")


async def _seed_system_user():
    """Ensure a system user and default operator exist."""
    from app.models.models import User, UserRole
    from app.core.security import hash_password
    from sqlalchemy import select

    async with async_session_factory() as session:
        # System user
        result = await session.execute(
            select(User).where(User.username == "system")
        )
        if not result.scalar_one_or_none():
            session.add(User(
                username="system",
                email="system@utsp.local",
                hashed_password=hash_password("system-internal-only"),
                role=UserRole.SYSTEM,
            ))

        # Default operator
        result = await session.execute(
            select(User).where(User.username == "operator")
        )
        if not result.scalar_one_or_none():
            session.add(User(
                username="operator",
                email="operator@utsp.local",
                hashed_password=hash_password("operator123"),
                role=UserRole.OPERATOR,
            ))

        # Default passenger
        result = await session.execute(
            select(User).where(User.username == "passenger")
        )
        if not result.scalar_one_or_none():
            session.add(User(
                username="passenger",
                email="passenger@utsp.local",
                hashed_password=hash_password("passenger123"),
                role=UserRole.PASSENGER,
            ))

        await session.commit()
        logger.info("seed_users_created")


# ── Create Application ───────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title="UTSP - Urban Transport Synchronization Platform",
        description=(
            "Real-time multimodal transport coordination platform that "
            "synchronizes train/metro arrivals, feeder buses, nearby road "
            "traffic, and station crowd levels."
        ),
        version=settings.APP_VERSION,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS
    cors_origins = [
        origin.strip()
        for origin in settings.CORS_ORIGINS.split(",")
        if origin.strip()
    ]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Custom middleware
    app.add_middleware(RequestLoggingMiddleware)
    if settings.METRICS_ENABLED:
        app.add_middleware(MetricsMiddleware)

    # Routers
    app.include_router(api_router)

    # Prometheus metrics endpoint
    @app.get("/metrics", include_in_schema=False)
    async def metrics():
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST,
        )

    # Health check
    @app.get("/health", tags=["Health"])
    async def health():
        return {
            "status": "healthy",
            "service": "utsp",
            "version": settings.APP_VERSION,
            "hub_id": settings.HUB_ID,
            "environment": settings.ENVIRONMENT,
        }

    @app.get("/ready", tags=["Health"])
    async def ready():
        """Readiness probe: checks DB and Redis connectivity."""
        checks = {}
        try:
            async with async_session_factory() as session:
                await session.execute(
                    __import__("sqlalchemy").text("SELECT 1")
                )
            checks["database"] = "ok"
        except Exception as e:
            checks["database"] = f"error: {str(e)}"

        try:
            redis = await get_redis()
            await redis.ping()
            checks["redis"] = "ok"
        except Exception as e:
            checks["redis"] = f"error: {str(e)}"

        all_ok = all(v == "ok" for v in checks.values())
        return {
            "status": "ready" if all_ok else "not_ready",
            "checks": checks,
        }

    return app


app = create_app()
