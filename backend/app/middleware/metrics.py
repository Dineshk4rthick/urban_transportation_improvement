"""
Prometheus metrics middleware and custom UTSP metrics.
"""
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import time

# ── HTTP Metrics ───────────────────────────────────────────────────

REQUEST_COUNT = Counter(
    "utsp_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)

REQUEST_DURATION = Histogram(
    "utsp_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)

# ── Business Metrics ──────────────────────────────────────────────

TRAIN_DELAY_GAUGE = Gauge(
    "utsp_train_delay_minutes",
    "Current max train delay in minutes",
    ["hub_id"],
)

BUS_HELD_COUNT = Gauge(
    "utsp_buses_held_total",
    "Number of currently held buses",
    ["hub_id"],
)

CROWD_DENSITY_GAUGE = Gauge(
    "utsp_crowd_density",
    "Current crowd density",
    ["hub_id", "zone"],
)

TRAFFIC_CONGESTION_GAUGE = Gauge(
    "utsp_traffic_congestion",
    "Current traffic congestion level",
    ["hub_id", "segment_id"],
)

ACTIONS_CREATED = Counter(
    "utsp_actions_created_total",
    "Total synchronization actions created",
    ["hub_id", "action_type", "impact"],
)

ACTIONS_APPROVED = Counter(
    "utsp_actions_approved_total",
    "Total actions approved",
    ["hub_id"],
)

ACTIONS_REJECTED = Counter(
    "utsp_actions_rejected_total",
    "Total actions rejected",
    ["hub_id"],
)

ENGINE_EVALUATION_DURATION = Histogram(
    "utsp_engine_evaluation_seconds",
    "Decision engine evaluation duration",
    ["hub_id"],
)

CROWD_REPORTS_SUBMITTED = Counter(
    "utsp_crowd_reports_submitted_total",
    "Total crowd reports submitted",
    ["hub_id", "category"],
)

CROWD_REPORTS_CORROBORATED = Counter(
    "utsp_crowd_reports_corroborated_total",
    "Total corroborated crowd reports",
    ["hub_id"],
)

WS_CONNECTIONS = Gauge(
    "utsp_websocket_connections",
    "Active WebSocket connections",
    ["channel"],
)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/metrics":
            return await call_next(request)

        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time

        # Normalize path for metrics (avoid high cardinality)
        path = request.url.path
        for segment in path.split("/"):
            if len(segment) > 20:
                path = path.replace(segment, "{id}")

        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=path,
            status_code=response.status_code,
        ).inc()

        REQUEST_DURATION.labels(
            method=request.method,
            endpoint=path,
        ).observe(duration)

        return response
