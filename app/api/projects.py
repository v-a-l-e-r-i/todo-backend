# Place at: wherever your existing projects.py router file lives
# (replaces the existing file — additions are the two new imports and the
# two new endpoints: POST /{project_id}/share and GET /shared/{token})

import asyncio
import uuid

from fastapi import APIRouter, status

from app.core.config import settings
from app.core.dependencies import CurrentUser, DbSession, ProjectServiceDep
from app.schemas.common import SuccessResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectRead,
    ProjectReadWithStats,
    ProjectShareRequest,
    ProjectUpdate,
    SharedProjectView,
)
from app.schemas.task import TaskPublicRead
from app.services.email_service import send_share_email
from app.services.project_service import ProjectService

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.post(
    "",
    response_model=SuccessResponse[ProjectRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a project",
)
async def create_project(payload: ProjectCreate, current_user: CurrentUser, service: ProjectServiceDep):
    project = await service.create(current_user.id, payload)
    return SuccessResponse(message="Project created", data=ProjectRead.model_validate(project))


@router.get(
    "",
    response_model=SuccessResponse[list[ProjectRead]],
    summary="List all projects owned by the current user",
)
async def list_projects(current_user: CurrentUser, service: ProjectServiceDep):
    projects = await service.list_for_owner(current_user.id)
    return SuccessResponse(data=[ProjectRead.model_validate(p) for p in projects])


# NOTE: this must be declared before "/{project_id}" only if your router ever
# gains a second single-segment route that could collide with "shared/{token}"
# — as written, "/shared/{token}" is a two-segment path so it can't collide
# with the one-segment "/{project_id}", but keeping it up top is good practice.
@router.get(
    "/shared/{token}",
    response_model=SuccessResponse[SharedProjectView],
    summary="Public, read-only view of a project shared via email (no auth)",
)
async def get_shared_project(token: str, db: DbSession):
    service = ProjectService(db)
    project, tasks = await service.get_shared_project(token)
    data = SharedProjectView(
        name=project.name,
        description=project.description,
        color=project.color,
        tasks=[TaskPublicRead.model_validate(t) for t in tasks],
    )
    return SuccessResponse(data=data)


@router.get(
    "/{project_id}",
    response_model=SuccessResponse[ProjectReadWithStats],
    summary="Get a single project (with task stats)",
)
async def get_project(project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep):
    project, total, completed = await service.get_with_stats(project_id, current_user.id)
    data = ProjectReadWithStats.model_validate(project)
    data.task_count = total
    data.completed_task_count = completed
    return SuccessResponse(data=data)


@router.patch(
    "/{project_id}",
    response_model=SuccessResponse[ProjectRead],
    summary="Update a project",
)
async def update_project(
    project_id: uuid.UUID, payload: ProjectUpdate, current_user: CurrentUser, service: ProjectServiceDep
):
    project = await service.update(project_id, current_user.id, payload)
    return SuccessResponse(message="Project updated", data=ProjectRead.model_validate(project))


@router.delete(
    "/{project_id}",
    response_model=SuccessResponse[None],
    summary="Delete a project (cascades to its tasks)",
)
async def delete_project(project_id: uuid.UUID, current_user: CurrentUser, service: ProjectServiceDep):
    await service.delete(project_id, current_user.id)
    return SuccessResponse(message="Project deleted", data=None)


@router.post(
    "/{project_id}/share",
    response_model=SuccessResponse[None],
    summary="Email a read-only link to this project's task list",
)
async def share_project(
    project_id: uuid.UUID,
    payload: ProjectShareRequest,
    current_user: CurrentUser,
    service: ProjectServiceDep,
):
    token = await service.create_share_token(project_id, current_user.id)
    project = await service.get(project_id, current_user.id)
    share_link = f"{settings.FRONTEND_URL}/shared/{token}"

    # SMTP send is blocking; run off the event loop so it doesn't stall other requests.
    await asyncio.to_thread(
        send_share_email, to_email=payload.email, project_name=project.name, share_link=share_link
    )

    return SuccessResponse(message="Share link sent", data=None)
