"""
WebSocket connection manager for real-time operator and passenger updates.
"""
import json
import asyncio
from datetime import datetime, timezone
from typing import Optional
from fastapi import WebSocket
import structlog

logger = structlog.get_logger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time updates.
    Supports multiple channels: operator, passenger, alerts.
    """

    def __init__(self):
        self._connections: dict[str, list[WebSocket]] = {
            "operator": [],
            "passenger": [],
            "alerts": [],
        }
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, channel: str = "operator"):
        """Accept and register a WebSocket connection."""
        await websocket.accept()
        async with self._lock:
            if channel not in self._connections:
                self._connections[channel] = []
            self._connections[channel].append(websocket)
        logger.info("ws_connected", channel=channel)

    async def disconnect(self, websocket: WebSocket, channel: str = "operator"):
        """Remove a WebSocket connection."""
        async with self._lock:
            if channel in self._connections:
                try:
                    self._connections[channel].remove(websocket)
                except ValueError:
                    pass
        logger.info("ws_disconnected", channel=channel)

    async def broadcast(self, channel: str, message: dict):
        """Send a message to all connections on a channel."""
        if channel not in self._connections:
            return

        dead_connections = []
        payload = json.dumps(message, default=str)

        for ws in self._connections[channel]:
            try:
                await ws.send_text(payload)
            except Exception:
                dead_connections.append(ws)

        # Clean up dead connections
        if dead_connections:
            async with self._lock:
                for ws in dead_connections:
                    try:
                        self._connections[channel].remove(ws)
                    except ValueError:
                        pass

    async def send_personal(self, websocket: WebSocket, message: dict):
        """Send a message to a specific connection."""
        try:
            await websocket.send_text(json.dumps(message, default=str))
        except Exception:
            pass

    async def broadcast_hub_state(self, state_data: dict):
        """Broadcast hub state to operator channel."""
        await self.broadcast("operator", {
            "type": "hub_state",
            "data": state_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    async def broadcast_passenger_update(self, data: dict):
        """Broadcast filtered update to passenger channel."""
        await self.broadcast("passenger", {
            "type": "passenger_update",
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    async def broadcast_alert(self, alert_data: dict):
        """Broadcast alert to all channels."""
        message = {
            "type": "alert",
            "data": alert_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await self.broadcast("operator", message)
        await self.broadcast("alerts", message)

    @property
    def connection_counts(self) -> dict[str, int]:
        return {ch: len(conns) for ch, conns in self._connections.items()}


# Singleton
ws_manager = ConnectionManager()
