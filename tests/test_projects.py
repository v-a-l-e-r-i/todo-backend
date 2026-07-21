import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_and_list_projects(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/api/v1/projects",
        json={"name": "Website Redesign", "description": "Q3 project", "color": "#ff0000"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    project = resp.json()["data"]
    assert project["name"] == "Website Redesign"

    list_resp = await client.get("/api/v1/projects", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()["data"]) == 1


async def test_get_project_with_stats(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post(
        "/api/v1/projects", json={"name": "Home"}, headers=auth_headers
    )
    project_id = create_resp.json()["data"]["id"]

    get_resp = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    data = get_resp.json()["data"]
    assert data["task_count"] == 0
    assert data["completed_task_count"] == 0


async def test_update_project(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post(
        "/api/v1/projects", json={"name": "Old Name"}, headers=auth_headers
    )
    project_id = create_resp.json()["data"]["id"]

    patch_resp = await client.patch(
        f"/api/v1/projects/{project_id}", json={"name": "New Name"}, headers=auth_headers
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["data"]["name"] == "New Name"


async def test_delete_project(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post(
        "/api/v1/projects", json={"name": "Temp"}, headers=auth_headers
    )
    project_id = create_resp.json()["data"]["id"]

    delete_resp = await client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert delete_resp.status_code == 200

    get_resp = await client.get(f"/api/v1/projects/{project_id}", headers=auth_headers)
    assert get_resp.status_code == 404


async def test_project_isolation_between_users(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post(
        "/api/v1/projects", json={"name": "Secret Project"}, headers=auth_headers
    )
    project_id = create_resp.json()["data"]["id"]

    await client.post(
        "/api/v1/auth/register",
        json={"username": "intruder", "email": "intruder@example.com", "password": "IntruderPass123"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "intruder@example.com", "password": "IntruderPass123"}
    )
    intruder_token = login_resp.json()["data"]["tokens"]["access_token"]
    intruder_headers = {"Authorization": f"Bearer {intruder_token}"}

    resp = await client.get(f"/api/v1/projects/{project_id}", headers=intruder_headers)
    assert resp.status_code == 403

    resp = await client.delete(f"/api/v1/projects/{project_id}", headers=intruder_headers)
    assert resp.status_code == 403
