from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_standalone_task(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/api/v1/tasks", json={"title": "Buy groceries"}, headers=auth_headers
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["title"] == "Buy groceries"
    assert data["project_id"] is None
    assert data["status"] == "TODO"


async def test_create_task_inside_project(client: AsyncClient, auth_headers: dict):
    project_resp = await client.post(
        "/api/v1/projects", json={"name": "Work"}, headers=auth_headers
    )
    project_id = project_resp.json()["data"]["id"]

    task_resp = await client.post(
        "/api/v1/tasks",
        json={"title": "Write report", "project_id": project_id, "priority": "HIGH"},
        headers=auth_headers,
    )
    assert task_resp.status_code == 201
    assert task_resp.json()["data"]["project_id"] == project_id


async def test_create_task_with_other_users_project_forbidden(client: AsyncClient, auth_headers: dict):
    await client.post(
        "/api/v1/auth/register",
        json={"username": "owner2", "email": "owner2@example.com", "password": "OwnerPass123"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "owner2@example.com", "password": "OwnerPass123"}
    )
    other_headers = {"Authorization": f"Bearer {login_resp.json()['data']['tokens']['access_token']}"}
    other_project = await client.post(
        "/api/v1/projects", json={"name": "Not yours"}, headers=other_headers
    )
    other_project_id = other_project.json()["data"]["id"]

    resp = await client.post(
        "/api/v1/tasks",
        json={"title": "Sneaky task", "project_id": other_project_id},
        headers=auth_headers,
    )
    assert resp.status_code == 403


async def test_update_task_status_sets_completed_at(client: AsyncClient, auth_headers: dict):
    create_resp = await client.post(
        "/api/v1/tasks", json={"title": "Finish PR"}, headers=auth_headers
    )
    task_id = create_resp.json()["data"]["id"]

    status_resp = await client.patch(
        f"/api/v1/tasks/{task_id}/status", json={"status": "DONE"}, headers=auth_headers
    )
    assert status_resp.status_code == 200
    data = status_resp.json()["data"]
    assert data["status"] == "DONE"
    assert data["completed_at"] is not None

    revert_resp = await client.patch(
        f"/api/v1/tasks/{task_id}/status", json={"status": "TODO"}, headers=auth_headers
    )
    assert revert_resp.json()["data"]["completed_at"] is None


async def test_move_task_between_projects(client: AsyncClient, auth_headers: dict):
    p1 = (await client.post("/api/v1/projects", json={"name": "P1"}, headers=auth_headers)).json()["data"]["id"]
    p2 = (await client.post("/api/v1/projects", json={"name": "P2"}, headers=auth_headers)).json()["data"]["id"]

    task_id = (
        await client.post(
            "/api/v1/tasks", json={"title": "Movable", "project_id": p1}, headers=auth_headers
        )
    ).json()["data"]["id"]

    move_resp = await client.patch(
        f"/api/v1/tasks/{task_id}/move", json={"project_id": p2}, headers=auth_headers
    )
    assert move_resp.status_code == 200
    assert move_resp.json()["data"]["project_id"] == p2

    unassign_resp = await client.patch(
        f"/api/v1/tasks/{task_id}/move", json={"project_id": None}, headers=auth_headers
    )
    assert unassign_resp.json()["data"]["project_id"] is None


async def test_delete_task(client: AsyncClient, auth_headers: dict):
    task_id = (
        await client.post("/api/v1/tasks", json={"title": "Temp task"}, headers=auth_headers)
    ).json()["data"]["id"]

    delete_resp = await client.delete(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert delete_resp.status_code == 200

    get_resp = await client.get(f"/api/v1/tasks/{task_id}", headers=auth_headers)
    assert get_resp.status_code == 404


async def test_task_isolation_between_users(client: AsyncClient, auth_headers: dict):
    task_id = (
        await client.post("/api/v1/tasks", json={"title": "Private"}, headers=auth_headers)
    ).json()["data"]["id"]

    await client.post(
        "/api/v1/auth/register",
        json={"username": "snoop", "email": "snoop@example.com", "password": "SnoopPass123"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login", json={"email": "snoop@example.com", "password": "SnoopPass123"}
    )
    snoop_headers = {"Authorization": f"Bearer {login_resp.json()['data']['tokens']['access_token']}"}

    resp = await client.get(f"/api/v1/tasks/{task_id}", headers=snoop_headers)
    assert resp.status_code == 403


async def test_filter_by_status_and_priority(client: AsyncClient, auth_headers: dict):
    await client.post(
        "/api/v1/tasks", json={"title": "Low one", "priority": "LOW"}, headers=auth_headers
    )
    await client.post(
        "/api/v1/tasks", json={"title": "High one", "priority": "HIGH"}, headers=auth_headers
    )

    resp = await client.get("/api/v1/tasks?priority=HIGH", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["data"][0]["title"] == "High one"


async def test_search_filter(client: AsyncClient, auth_headers: dict):
    await client.post("/api/v1/tasks", json={"title": "Team meeting notes"}, headers=auth_headers)
    await client.post("/api/v1/tasks", json={"title": "Unrelated task"}, headers=auth_headers)

    resp = await client.get("/api/v1/tasks?search=meeting", headers=auth_headers)
    body = resp.json()
    assert body["total"] == 1
    assert "meeting" in body["data"][0]["title"].lower()


async def test_overdue_filter(client: AsyncClient, auth_headers: dict):
    past = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()

    await client.post(
        "/api/v1/tasks", json={"title": "Overdue task", "due_date": past}, headers=auth_headers
    )
    await client.post(
        "/api/v1/tasks", json={"title": "Future task", "due_date": future}, headers=auth_headers
    )

    resp = await client.get("/api/v1/tasks?overdue=true", headers=auth_headers)
    body = resp.json()
    assert body["total"] == 1
    assert body["data"][0]["title"] == "Overdue task"


async def test_pagination(client: AsyncClient, auth_headers: dict):
    for i in range(5):
        await client.post("/api/v1/tasks", json={"title": f"Task {i}"}, headers=auth_headers)

    resp = await client.get("/api/v1/tasks?page=1&size=2", headers=auth_headers)
    body = resp.json()
    assert len(body["data"]) == 2
    assert body["total"] == 5
    assert body["pages"] == 3


async def test_validation_error_on_missing_title(client: AsyncClient, auth_headers: dict):
    resp = await client.post("/api/v1/tasks", json={}, headers=auth_headers)
    assert resp.status_code == 422
    assert resp.json()["success"] is False
