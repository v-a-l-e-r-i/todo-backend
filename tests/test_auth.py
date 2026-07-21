import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_success(client: AsyncClient):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "alice", "email": "alice@example.com", "password": "AlicePass123"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    assert body["data"]["email"] == "alice@example.com"
    assert "password" not in body["data"]


async def test_register_duplicate_email_conflict(client: AsyncClient):
    payload = {"username": "bob", "email": "bob@example.com", "password": "BobPass123"}
    await client.post("/api/v1/auth/register", json=payload)
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "bob2", "email": "bob@example.com", "password": "BobPass123"},
    )
    assert resp.status_code == 409
    assert resp.json()["success"] is False


async def test_register_weak_password_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"username": "carl", "email": "carl@example.com", "password": "allletters"},
    )
    assert resp.status_code == 422


async def test_login_success(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "dave", "email": "dave@example.com", "password": "DavePass123"},
    )
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "dave@example.com", "password": "DavePass123"}
    )
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert "access_token" in data["tokens"]
    assert "refresh_token" in data["tokens"]


async def test_login_wrong_password(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "erin", "email": "erin@example.com", "password": "ErinPass123"},
    )
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "erin@example.com", "password": "WrongPass123"}
    )
    assert resp.status_code == 401


async def test_get_me_requires_token(client: AsyncClient):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


async def test_get_me_with_token(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["email"] == "tester@example.com"


async def test_refresh_and_logout_flow(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "frank", "email": "frank@example.com", "password": "FrankPass123"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "frank@example.com", "password": "FrankPass123"}
    )
    tokens = login_resp.json()["data"]["tokens"]

    refresh_resp = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.json()["data"]

    # The old refresh token should now be revoked (rotation).
    reuse_resp = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert reuse_resp.status_code == 401

    logout_headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
    logout_resp = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers=logout_headers,
    )
    assert logout_resp.status_code == 200
