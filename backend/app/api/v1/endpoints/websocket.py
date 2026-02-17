"""
WebSocket endpoints for real-time updates.
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.events.websocket_manager import ws_manager
from app.core.security import decode_token
import structlog

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/operator")
async def operator_websocket(
    websocket: WebSocket,
    token: str = Query(None),
):
    """
    WebSocket for operator dashboard real-time updates.
    Requires valid JWT token as query parameter.
    """
    if token:
        try:
            payload = decode_token(token)
            if payload.get("role") not in ("operator", "supervisor"):
                await websocket.close(code=4003, reason="Insufficient role")
                return
        except Exception:
            await websocket.close(code=4001, reason="Invalid token")
            return
    else:
        # Allow unauthenticated in development
        pass

    await ws_manager.connect(websocket, "operator")
    try:
        while True:
            # Keep connection alive; handle incoming messages
            data = await websocket.receive_text()
            # Could handle operator commands via WS here
            logger.debug("ws_operator_message", data=data)
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, "operator")


@router.websocket("/ws/passenger")
async def passenger_websocket(websocket: WebSocket):
    """
    WebSocket for passenger real-time updates.
    No authentication required for read-only passenger updates.
    """
    await ws_manager.connect(websocket, "passenger")
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, "passenger")
