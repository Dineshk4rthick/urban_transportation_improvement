"""
Hub state & actions endpoint tests.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_hub_state(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/hub/state", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "trains" in data
    assert "buses" in data
    assert "crowd" in data
    assert "traffic" in data
    assert "summary" in data


@pytest.mark.asyncio
async def test_hub_summary(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/hub/summary", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "sync_status" in data
    assert "total_trains" in data


@pytest.mark.asyncio
async def test_actions_list(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/actions/", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_pending_actions(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/actions/pending", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"
