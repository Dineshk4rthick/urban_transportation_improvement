"""
Crowd, traffic, and passenger ETA endpoint tests.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_crowd_ingest_and_list(client: AsyncClient, auth_headers: dict):
    payload = {
        "zone_id": "platform_1",
        "density": 0.72,
        "headcount": 180,
        "crowd_level": "high",
    }
    resp = await client.post("/api/v1/crowd/ingest", json=payload, headers=auth_headers)
    assert resp.status_code == 200

    resp = await client.get("/api/v1/crowd/", headers=auth_headers)
    assert resp.status_code == 200
    zones = resp.json()
    assert any(z["zone_id"] == "platform_1" for z in zones)


@pytest.mark.asyncio
async def test_traffic_ingest_and_list(client: AsyncClient, auth_headers: dict):
    payload = {
        "segment_id": "anna_salai_north",
        "congestion_index": 0.65,
        "avg_speed_kmh": 18.5,
        "incident_active": False,
    }
    resp = await client.post("/api/v1/traffic/ingest", json=payload, headers=auth_headers)
    assert resp.status_code == 200

    resp = await client.get("/api/v1/traffic/", headers=auth_headers)
    assert resp.status_code == 200
    segments = resp.json()
    assert any(s["segment_id"] == "anna_salai_north" for s in segments)


@pytest.mark.asyncio
async def test_passenger_eta_public(client: AsyncClient):
    """ETA endpoint should be publicly accessible."""
    resp = await client.get("/api/v1/passenger/eta")
    assert resp.status_code == 200
    data = resp.json()
    assert "hub_name" in data
    assert "trains" in data
    assert "buses" in data
    assert "crowd_summary" in data


@pytest.mark.asyncio
async def test_crowd_report_submit(client: AsyncClient):
    """Crowd reports should be publicly submittable."""
    payload = {
        "zone_id": "main_concourse",
        "category": "overcrowding",
        "severity": 4,
        "description": "Very packed near gate 3",
    }
    resp = await client.post("/api/v1/reports/", json=payload)
    assert resp.status_code in (200, 201)
