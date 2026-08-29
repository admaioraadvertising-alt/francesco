from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_register_login_and_me_flow(client):
    register = await client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "supersecret123", "full_name": "Jane"},
    )
    assert register.status_code == 201
    token = register.json()["access_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "user@example.com"

    login = await client.post("/api/auth/login", json={"email": "user@example.com", "password": "supersecret123"})
    assert login.status_code == 200
    assert "access_token" in login.json()


@pytest.mark.asyncio
async def test_duplicate_registration_is_rejected(client):
    payload = {"email": "dupe@example.com", "password": "supersecret123"}
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201
    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 422


@pytest.mark.asyncio
async def test_wrong_password_is_rejected(client):
    await client.post("/api/auth/register", json={"email": "wp@example.com", "password": "supersecret123"})
    resp = await client.post("/api/auth/login", json={"email": "wp@example.com", "password": "wrong-password"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_missing_bearer_token_is_rejected(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_invalid_bearer_token_is_rejected(client):
    resp = await client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_health_endpoint(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
