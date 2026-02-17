"""
API v1 router: aggregates all endpoint modules.
"""
from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, trains, buses, crowd, traffic, actions, hub, reports, passenger, websocket,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(trains.router)
api_router.include_router(buses.router)
api_router.include_router(crowd.router)
api_router.include_router(traffic.router)
api_router.include_router(actions.router)
api_router.include_router(hub.router)
api_router.include_router(reports.router)
api_router.include_router(passenger.router)
api_router.include_router(websocket.router)
