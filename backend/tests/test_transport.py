"""
Train & Bus API endpoint tests.
"""
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta


@pytest.mark.asyncio
async def test_train_ingest_and_list(client: AsyncClient, auth_headers: dict):
    arrival = (datetime.utcnow() + timedelta(minutes=30)).isoformat()
    payload = {
        "train_id": "T-101",
        "line": "Blue Line",
        "direction": "Northbound",
        "scheduled_arrival": arrival,
        "estimated_arrival": arrival,
        "delay_minutes": 0,
        "status": "on_time",
        "passenger_load": 0.45,
    }
    resp = await client.post("/api/v1/trains/ingest", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["train_id"] == "T-101"

    # List
    resp = await client.get("/api/v1/trains/", headers=auth_headers)
    assert resp.status_code == 200
    trains = resp.json()
    assert any(t["train_id"] == "T-101" for t in trains)


@pytest.mark.asyncio
async def test_delayed_trains(client: AsyncClient, auth_headers: dict):
    arrival = (datetime.utcnow() + timedelta(minutes=20)).isoformat()
    est = (datetime.utcnow() + timedelta(minutes=30)).isoformat()
    await client.post("/api/v1/trains/ingest", json={
        "train_id": "T-DELAY",
        "line": "Red Line",
        "direction": "Southbound",
        "scheduled_arrival": arrival,
        "estimated_arrival": est,
        "delay_minutes": 10,
        "status": "delayed",
    }, headers=auth_headers)

    resp = await client.get("/api/v1/trains/delayed", headers=auth_headers)
    assert resp.status_code == 200
    delayed = resp.json()
    assert any(t["train_id"] == "T-DELAY" for t in delayed)


@pytest.mark.asyncio
async def test_bus_ingest_hold_release(client: AsyncClient, auth_headers: dict):
    # Ingest a bus
    payload = {
        "bus_id": "B-201",
        "route_id": "R-15",
        "status": "running",
        "latitude": 13.08,
        "longitude": 80.27,
        "speed_kmh": 25.0,
        "heading": 90.0,
        "passenger_count": 30,
        "capacity": 50,
    }
    resp = await client.post("/api/v1/buses/ingest", json=payload, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["bus_id"] == "B-201"

    # Hold
    resp = await client.post("/api/v1/buses/B-201/hold", json={
        "reason": "Train delay",
        "hold_minutes": 5,
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "held"

    # Release
    resp = await client.post("/api/v1/buses/B-201/release", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "running"


@pytest.mark.asyncio
async def test_bus_list(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/buses/", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
