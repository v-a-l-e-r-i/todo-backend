import math
import uuid
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, TaskServiceDep
from app.schemas.common import PaginatedResponse, SuccessResponse
from app.schemas.task import (
    TaskCreate,
    TaskFilterParams,
    TaskMove,
    TaskRead,
    TaskStatusUpdate,
    TaskUpdate,
)

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "",
    response_model=SuccessResponse[TaskRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a task (standalone or inside a project)",
)
async def create_task(payload: TaskCreate, current_user: CurrentUser, service: TaskServiceDep):
    task = await service.create(current_user.id, payload)
    return SuccessResponse(message="Task created", data=TaskRead.model_validate(task))


@router.get(
    "",
    response_model=PaginatedResponse[TaskRead],
    summary="List the current user's tasks with filtering, search, sorting and pagination",
)
async def list_tasks(
    current_user: CurrentUser,
    service: TaskServiceDep,
    filters: Annotated[TaskFilterParams, Query()],
):
    tasks, total = await service.list_paginated(current_user.id, filters)
    pages = math.ceil(total / filters.size) if total else 0
    return PaginatedResponse(
        data=[TaskRead.model_validate(t) for t in tasks],
        page=filters.page,
        size=filters.size,
        total=total,
        pages=pages,
    )


@router.get(
    "/{task_id}",
    response_model=SuccessResponse[TaskRead],
    summary="Get a single task",
)
async def get_task(task_id: uuid.UUID, current_user: CurrentUser, service: TaskServiceDep):
    task = await service.get(task_id, current_user.id)
    return SuccessResponse(data=TaskRead.model_validate(task))


@router.patch(
    "/{task_id}",
    response_model=SuccessResponse[TaskRead],
    summary="Update a task's fields",
)
async def update_task(
    task_id: uuid.UUID, payload: TaskUpdate, current_user: CurrentUser, service: TaskServiceDep
):
    task = await service.update(task_id, current_user.id, payload)
    return SuccessResponse(message="Task updated", data=TaskRead.model_validate(task))


@router.delete(
    "/{task_id}",
    response_model=SuccessResponse[None],
    summary="Delete a task",
)
async def delete_task(task_id: uuid.UUID, current_user: CurrentUser, service: TaskServiceDep):
    await service.delete(task_id, current_user.id)
    return SuccessResponse(message="Task deleted", data=None)


@router.patch(
    "/{task_id}/status",
    response_model=SuccessResponse[TaskRead],
    summary="Change a task's status (auto-updates completed_at)",
)
async def update_task_status(
    task_id: uuid.UUID, payload: TaskStatusUpdate, current_user: CurrentUser, service: TaskServiceDep
):
    task = await service.set_status(task_id, current_user.id, payload)
    return SuccessResponse(message="Task status updated", data=TaskRead.model_validate(task))


@router.patch(
    "/{task_id}/move",
    response_model=SuccessResponse[TaskRead],
    summary="Move a task into a different project, or make it standalone",
)
async def move_task(
    task_id: uuid.UUID, payload: TaskMove, current_user: CurrentUser, service: TaskServiceDep
):
    task = await service.move(task_id, current_user.id, payload)
    return SuccessResponse(message="Task moved", data=TaskRead.model_validate(task))
