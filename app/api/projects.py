import uuid

from fastapi import APIRouter, status

from app.core.dependencies import CurrentUser, ProjectServiceDep
from app.schemas.common import SuccessResponse
from app.schemas.project import ProjectCreate, ProjectRead, ProjectReadWithStats, ProjectUpdate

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
