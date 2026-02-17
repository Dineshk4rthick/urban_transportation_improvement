"""
Event pipeline using Redis Streams for real-time event ingestion and distribution.

Streams:
- utsp:events:train     - Train status updates
- utsp:events:bus       - Bus GPS telemetry
- utsp:events:crowd     - Station crowd readings
- utsp:events:traffic   - Road traffic updates
- utsp:events:actions   - Synchronization actions
- utsp:events:reports   - Crowdsource reports

Consumer groups enable multiple workers to process events in parallel.
"""
import json
from datetime import datetime, timezone
from typing import Optional, Callable, Any
from app.core.redis import get_redis
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

# Stream names
STREAM_TRAIN = "utsp:events:train"
STREAM_BUS = "utsp:events:bus"
STREAM_CROWD = "utsp:events:crowd"
STREAM_TRAFFIC = "utsp:events:traffic"
STREAM_ACTIONS = "utsp:events:actions"
STREAM_REPORTS = "utsp:events:reports"
STREAM_HUB_STATE = "utsp:events:hub_state"

ALL_STREAMS = [
    STREAM_TRAIN, STREAM_BUS, STREAM_CROWD,
    STREAM_TRAFFIC, STREAM_ACTIONS, STREAM_REPORTS,
    STREAM_HUB_STATE,
]

# Pub/Sub channels
CHANNEL_OPERATOR = "utsp:channel:operator"
CHANNEL_PASSENGER = "utsp:channel:passenger"
CHANNEL_ALERTS = "utsp:channel:alerts"


class EventPipeline:
    """Redis Streams-based event pipeline for real-time data flow."""

    def __init__(self):
        self._redis = None

    async def _get_redis(self):
        if self._redis is None:
            self._redis = await get_redis()
        return self._redis

    async def initialize(self):
        """Create consumer groups for all streams."""
        redis = await self._get_redis()
        group = settings.REDIS_CONSUMER_GROUP

        for stream in ALL_STREAMS:
            try:
                await redis.xgroup_create(
                    stream, group, id="0", mkstream=True
                )
                logger.info("consumer_group_created", stream=stream, group=group)
            except Exception:
                # Group already exists
                pass

    async def publish_event(
        self,
        stream: str,
        event_type: str,
        data: dict,
        hub_id: Optional[str] = None,
    ) -> str:
        """Publish an event to a Redis stream."""
        redis = await self._get_redis()

        event = {
            "type": event_type,
            "hub_id": hub_id or settings.HUB_ID,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": json.dumps(data),
        }

        message_id = await redis.xadd(
            stream,
            event,
            maxlen=settings.REDIS_STREAM_MAX_LEN,
        )

        logger.debug(
            "event_published",
            stream=stream,
            type=event_type,
            message_id=message_id,
        )
        return message_id

    async def publish_to_channel(self, channel: str, message: dict):
        """Publish a message to a Redis Pub/Sub channel."""
        redis = await self._get_redis()
        await redis.publish(channel, json.dumps(message))

    async def broadcast_hub_state(self, state_data: dict):
        """Broadcast hub state update to all channels."""
        await self.publish_to_channel(CHANNEL_OPERATOR, {
            "type": "hub_state",
            "data": state_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        # Filtered view for passengers
        passenger_data = {
            k: v for k, v in state_data.items()
            if k in ["trains", "buses", "crowd_level", "advisories", "hub_id"]
        }
        await self.publish_to_channel(CHANNEL_PASSENGER, {
            "type": "passenger_update",
            "data": passenger_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    async def broadcast_action(self, action_data: dict):
        """Broadcast new action to operator channel."""
        await self.publish_to_channel(CHANNEL_OPERATOR, {
            "type": "action_update",
            "data": action_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    async def broadcast_alert(self, alert_data: dict):
        """Broadcast alert to all channels."""
        await self.publish_to_channel(CHANNEL_ALERTS, {
            "type": "alert",
            "data": alert_data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    async def consume_stream(
        self,
        stream: str,
        consumer_name: str,
        handler: Callable,
        count: int = 10,
        block: int = 5000,
    ):
        """Consume events from a stream using consumer group."""
        redis = await self._get_redis()
        group = settings.REDIS_CONSUMER_GROUP

        while True:
            try:
                messages = await redis.xreadgroup(
                    group, consumer_name,
                    {stream: ">"},
                    count=count,
                    block=block,
                )

                if messages:
                    for stream_name, entries in messages:
                        for message_id, data in entries:
                            try:
                                parsed = {
                                    k: v for k, v in data.items()
                                }
                                if "data" in parsed:
                                    parsed["data"] = json.loads(parsed["data"])
                                await handler(parsed)
                                await redis.xack(stream, group, message_id)
                            except Exception as e:
                                logger.error(
                                    "event_processing_error",
                                    stream=stream,
                                    message_id=message_id,
                                    error=str(e),
                                )
            except Exception as e:
                logger.error("stream_consume_error", stream=stream, error=str(e))
                import asyncio
                await asyncio.sleep(1)


# Singleton
event_pipeline = EventPipeline()
