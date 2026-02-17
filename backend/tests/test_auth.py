"""
Auth endpoint tests.
"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient):
    # Register
    resp = await client.post("/api/v1/auth/register", json={
        "username": "auth_test_user",
        "password": "securepass",
        "role": "passenger",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "auth_test_user"
    assert data["role"] == "passenger"

    # Login
    resp = await client.post("/api/v1/auth/login", data={
        "username": "auth_test_user",
        "password": "securepass",
    })
    assert resp.status_code == 200
    tokens = resp.json()
    assert "access_token" in tokens
    assert tokens["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={
        "username": "wrong_pw_user",
        "password": "correct",
        "role": "passenger",
    })
    resp = await client.post("/api/v1/auth/login", data={
        "username": "wrong_pw_user",
        "password": "wrong",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_endpoint(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["username"] == "test_operator"


@pytest.mark.asyncio
async def test_protected_without_token(client: AsyncClient):
    resp = await client.get("/api/v1/trains/")
    assert resp.status_code in (401, 403)
