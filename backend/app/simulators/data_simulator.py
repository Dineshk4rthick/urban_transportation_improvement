"""
Data feed simulator: generates realistic transport data for development/testing.

Simulates:
- Train arrivals with random delays
- Bus GPS telemetry with movement
- Station crowd density fluctuations
- Road traffic congestion patterns
- Crowdsource reports

Runs as an async background task that continuously feeds data to the API.
"""
import asyncio
import random
import math
from datetime import datetime, timezone, timedelta
import httpx
import structlog

logger = structlog.get_logger(__name__)

# ── Configuration ─────────────────────────────────────────────────

API_BASE = "http://localhost:8000/api/v1"
SYSTEM_TOKEN = None  # Set after login

HUB_LAT = 13.0827
HUB_LON = 80.2707

TRAIN_LINES = [
    {"number": "EX-101", "line": "Blue Line", "origin": "Airport", "dest": "Central"},
    {"number": "EX-102", "line": "Blue Line", "origin": "Central", "dest": "Airport"},
    {"number": "EX-201", "line": "Red Line", "origin": "North Terminal", "dest": "Central"},
    {"number": "EX-202", "line": "Red Line", "origin": "Central", "dest": "North Terminal"},
    {"number": "EX-301", "line": "Green Line", "origin": "Tech Park", "dest": "Central"},
    {"number": "SB-401", "line": "Suburban", "origin": "Beach Station", "dest": "Central"},
]

BUS_ROUTES = [
    {"number": "B-01", "route_id": "R1", "name": "Hub ↔ East District"},
    {"number": "B-02", "route_id": "R2", "name": "Hub ↔ West Market"},
    {"number": "B-03", "route_id": "R3", "name": "Hub ↔ University"},
    {"number": "B-04", "route_id": "R4", "name": "Hub ↔ Industrial Zone"},
    {"number": "B-05", "route_id": "R5", "name": "Hub ↔ Residential North"},
    {"number": "B-06", "route_id": "R6", "name": "Hub ↔ Medical Center"},
    {"number": "B-07", "route_id": "R7", "name": "Hub ↔ South Gate"},
    {"number": "B-08", "route_id": "R8", "name": "Hub ↔ Shopping Mall"},
]

ROAD_SEGMENTS = [
    {"id": "SEG-N1", "name": "North Approach Road", "dir": "inbound"},
    {"id": "SEG-N2", "name": "North Exit Road", "dir": "outbound"},
    {"id": "SEG-E1", "name": "East Station Road", "dir": "inbound"},
    {"id": "SEG-E2", "name": "East Station Road", "dir": "outbound"},
    {"id": "SEG-S1", "name": "South Ring Road", "dir": "inbound"},
    {"id": "SEG-W1", "name": "West Boulevard", "dir": "inbound"},
]

CROWD_ZONES = ["platform_1", "platform_2", "concourse", "exit_north", "exit_south", "ticket_hall"]

STOPS = ["Stop A", "Stop B", "Stop C", "Stop D", "Stop E", "Hub"]


async def get_system_token(client: httpx.AsyncClient) -> str:
    """Login as system user to get API token."""
    global SYSTEM_TOKEN
    if SYSTEM_TOKEN:
        return SYSTEM_TOKEN

    resp = await client.post(f"{API_BASE}/auth/login", json={
        "username": "system",
        "password": "system-internal-only",
    })
    if resp.status_code == 200:
        SYSTEM_TOKEN = resp.json()["access_token"]
        return SYSTEM_TOKEN
    else:
        raise RuntimeError(f"Cannot login as system: {resp.text}")


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ── Simulators ────────────────────────────────────────────────────

async def simulate_trains(client: httpx.AsyncClient, token: str):
    """Generate train arrival updates."""
    while True:
        try:
            now = datetime.now(timezone.utc)
            for train_cfg in TRAIN_LINES:
                # Schedule trains every 15-30 minutes
                offset = random.randint(5, 30)
                scheduled = now + timedelta(minutes=offset)

                # Random delay (most on time, some delayed)
                delay = 0
                if random.random() < 0.3:
                    delay = random.choice([3, 5, 7, 10, 15])

                status = "on_time" if delay == 0 else "delayed"
                estimated = scheduled + timedelta(minutes=delay)

                await client.post(
                    f"{API_BASE}/trains/",
                    json={
                        "train_number": train_cfg["number"],
                        "line_name": train_cfg["line"],
                        "origin": train_cfg["origin"],
                        "destination": train_cfg["dest"],
                        "scheduled_arrival": scheduled.isoformat(),
                        "estimated_arrival": estimated.isoformat(),
                        "delay_minutes": delay,
                        "status": status,
                        "platform": str(random.randint(1, 4)),
                        "passenger_load": round(random.uniform(0.2, 0.95), 2),
                        "source_feed": "simulator",
                    },
                    headers=auth_headers(token),
                )

            logger.info("trains_simulated", count=len(TRAIN_LINES))
        except Exception as e:
            logger.error("train_simulation_error", error=str(e))

        await asyncio.sleep(30)  # Every 30 seconds


async def simulate_buses(client: httpx.AsyncClient, token: str):
    """Generate bus GPS telemetry updates."""
    bus_positions = {}

    while True:
        try:
            for bus_cfg in BUS_ROUTES:
                bus_num = bus_cfg["number"]

                # Initialize or update position
                if bus_num not in bus_positions:
                    angle = random.uniform(0, 2 * math.pi)
                    distance = random.uniform(0.01, 0.05)  # ~1-5 km
                    bus_positions[bus_num] = {
                        "lat": HUB_LAT + distance * math.sin(angle),
                        "lon": HUB_LON + distance * math.cos(angle),
                        "heading": random.uniform(0, 360),
                        "stop_idx": 0,
                    }

                pos = bus_positions[bus_num]
                # Move toward hub
                pos["lat"] += (HUB_LAT - pos["lat"]) * 0.1 + random.uniform(-0.001, 0.001)
                pos["lon"] += (HUB_LON - pos["lon"]) * 0.1 + random.uniform(-0.001, 0.001)

                # Calculate ETA based on distance
                dist = math.sqrt((pos["lat"] - HUB_LAT)**2 + (pos["lon"] - HUB_LON)**2)
                eta = max(1, dist * 2000)  # Rough minutes

                stop_idx = min(pos["stop_idx"], len(STOPS) - 1)

                await client.post(
                    f"{API_BASE}/buses/",
                    json={
                        "bus_number": bus_num,
                        "route_id": bus_cfg["route_id"],
                        "route_name": bus_cfg["name"],
                        "status": "en_route",
                        "latitude": round(pos["lat"], 6),
                        "longitude": round(pos["lon"], 6),
                        "heading": round(pos["heading"], 1),
                        "speed_kmh": round(random.uniform(15, 45), 1),
                        "current_stop": STOPS[stop_idx],
                        "next_stop": STOPS[min(stop_idx + 1, len(STOPS) - 1)],
                        "eta_to_hub_minutes": round(eta, 1),
                        "passenger_count": random.randint(5, 45),
                        "capacity": 50,
                    },
                    headers=auth_headers(token),
                )

                # Advance stop
                pos["stop_idx"] = (pos["stop_idx"] + 1) % len(STOPS)
                if pos["stop_idx"] == 0:
                    # Reset to outer position
                    angle = random.uniform(0, 2 * math.pi)
                    distance = random.uniform(0.02, 0.05)
                    pos["lat"] = HUB_LAT + distance * math.sin(angle)
                    pos["lon"] = HUB_LON + distance * math.cos(angle)

            logger.info("buses_simulated", count=len(BUS_ROUTES))
        except Exception as e:
            logger.error("bus_simulation_error", error=str(e))

        await asyncio.sleep(10)  # Every 10 seconds


async def simulate_crowd(client: httpx.AsyncClient, token: str):
    """Generate station crowd density readings."""
    while True:
        try:
            hour = datetime.now().hour

            # Higher density during peak hours
            is_peak = hour in range(7, 10) or hour in range(17, 20)
            base_density = 0.6 if is_peak else 0.3

            for zone in CROWD_ZONES:
                density = min(1.0, max(0.0,
                    base_density + random.uniform(-0.15, 0.25)
                ))
                capacity = random.choice([200, 300, 500, 800])
                count = int(density * capacity)

                await client.post(
                    f"{API_BASE}/crowd/",
                    json={
                        "zone": zone,
                        "density": round(density, 3),
                        "estimated_count": count,
                        "capacity": capacity,
                        "source": "simulator",
                    },
                    headers=auth_headers(token),
                )

            logger.info("crowd_simulated", zones=len(CROWD_ZONES))
        except Exception as e:
            logger.error("crowd_simulation_error", error=str(e))

        await asyncio.sleep(15)  # Every 15 seconds


async def simulate_traffic(client: httpx.AsyncClient, token: str):
    """Generate road traffic data."""
    while True:
        try:
            hour = datetime.now().hour
            is_peak = hour in range(7, 10) or hour in range(17, 20)
            base_congestion = 0.6 if is_peak else 0.25

            for seg in ROAD_SEGMENTS:
                congestion = min(1.0, max(0.0,
                    base_congestion + random.uniform(-0.2, 0.3)
                ))
                free_flow_speed = 50
                avg_speed = free_flow_speed * (1 - congestion * 0.7)
                incident = random.random() < 0.05  # 5% chance

                await client.post(
                    f"{API_BASE}/traffic/",
                    json={
                        "segment_id": seg["id"],
                        "segment_name": seg["name"],
                        "direction": seg["dir"],
                        "congestion_level": round(congestion, 3),
                        "average_speed_kmh": round(avg_speed, 1),
                        "free_flow_speed_kmh": free_flow_speed,
                        "travel_time_seconds": int(300 / max(avg_speed, 5) * 60),
                        "free_flow_travel_time_seconds": int(300 / free_flow_speed * 60),
                        "incident_reported": incident,
                        "source": "simulator",
                    },
                    headers=auth_headers(token),
                )

            logger.info("traffic_simulated", segments=len(ROAD_SEGMENTS))
        except Exception as e:
            logger.error("traffic_simulation_error", error=str(e))

        await asyncio.sleep(20)  # Every 20 seconds


async def simulate_crowd_reports(client: httpx.AsyncClient, token: str):
    """Generate crowdsource reports from simulated passengers."""
    # Login as passenger
    resp = await client.post(f"{API_BASE}/auth/login", json={
        "username": "passenger",
        "password": "passenger123",
    })
    if resp.status_code != 200:
        logger.error("cannot_login_as_passenger")
        return
    passenger_token = resp.json()["access_token"]

    while True:
        try:
            if random.random() < 0.3:  # 30% chance each cycle
                category = random.choice(["crowd", "delay", "safety"])
                severity = random.randint(1, 5)
                zone = random.choice(CROWD_ZONES)

                report_data = {
                    "category": category,
                    "severity": severity,
                    "description": f"Simulated {category} report at {zone}",
                    "zone": zone,
                }

                if category == "delay":
                    report_data["estimated_delay_minutes"] = random.randint(3, 20)
                if category == "crowd":
                    report_data["estimated_crowd_level"] = random.choice([
                        "low", "moderate", "high", "critical"
                    ])

                await client.post(
                    f"{API_BASE}/reports/",
                    json=report_data,
                    headers=auth_headers(passenger_token),
                )
                logger.info("crowd_report_simulated", category=category)
        except Exception as e:
            logger.error("report_simulation_error", error=str(e))

        await asyncio.sleep(45)  # Every 45 seconds


# ── Main Simulator Orchestrator ──────────────────────────────────

async def run_all_simulators():
    """Launch all simulators concurrently."""
    logger.info("starting_all_simulators")

    # Wait for API to be ready
    async with httpx.AsyncClient(timeout=30) as client:
        for attempt in range(30):
            try:
                resp = await client.get("http://localhost:8000/health")
                if resp.status_code == 200:
                    break
            except Exception:
                pass
            logger.info("waiting_for_api", attempt=attempt)
            await asyncio.sleep(2)

        token = await get_system_token(client)

        await asyncio.gather(
            simulate_trains(client, token),
            simulate_buses(client, token),
            simulate_crowd(client, token),
            simulate_traffic(client, token),
            simulate_crowd_reports(client, token),
        )


if __name__ == "__main__":
    asyncio.run(run_all_simulators())
