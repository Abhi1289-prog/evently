import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success_and_ignores_client_role(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json={
            "name": "Alice",
            "email": "Alice@Example.com",
            "password": "Password1",
            "role": "admin",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "user"


@pytest.mark.asyncio
async def test_register_duplicate_email_rejected(client: AsyncClient):
    payload = {"name": "Alice", "email": "dup@example.com", "password": "Password1"}
    r1 = await client.post("/api/auth/register", json=payload)
    assert r1.status_code == 201

    r2 = await client.post("/api/auth/register", json=payload)
    assert r2.status_code == 409
    assert "already registered" in r2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_register_weak_password_rejected(client: AsyncClient):
    resp = await client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "weak@example.com", "password": "weakpass"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login_success_and_me(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob@example.com", "password": "Password1"},
    )
    login = await client.post(
        "/api/auth/login",
        json={"email": "bob@example.com", "password": "Password1"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "bob@example.com"


@pytest.mark.asyncio
async def test_login_incorrect_password_rejected(client: AsyncClient):
    await client.post(
        "/api/auth/register",
        json={"name": "Bob", "email": "bob2@example.com", "password": "Password1"},
    )
    login = await client.post(
        "/api/auth/login",
        json={"email": "bob2@example.com", "password": "WrongPassword1"},
    )
    assert login.status_code == 401


@pytest.mark.asyncio
async def test_unauthorized_access_rejected(client: AsyncClient):
    assert (await client.get("/api/events")).status_code == 401
    assert (
        await client.get("/api/events", headers={"Authorization": "Bearer invalid.token"})
    ).status_code == 401
