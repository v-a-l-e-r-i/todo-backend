# Place at: app/schemas/task.py (replaces the existing file — only addition
# is the TaskPublicRead class at the bottom, used by the public share view)

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.task import TaskPriority, TaskStatus


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, examples=["Write project proposal"])
    description: str | None = Field(default=None, max_length=4000)
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: datetime | None = None
    project_id: uuid.UUID | None = Field(
        default=None, description="Omit or set to null for a standalone task"
    )


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    priority: TaskPriority | None = None
    due_date: datetime | None = None
    status: TaskStatus | None = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


class TaskMove(BaseModel):
    project_id: uuid.UUID | None = Field(
        default=None, description="Target project id, or null to make the task standalone"
    )


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: datetime | None
    completed_at: datetime | None
    project_id: uuid.UUID | None
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class TaskFilterParams(BaseModel):
    """Query-parameter container used by the GET /tasks endpoint."""

    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    project_id: uuid.UUID | None = None
    search: str | None = None
    overdue: bool | None = None
    due_today: bool | None = None
    completed: bool | None = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)
    sort: str = Field(
        default="-created_at",
        description="Sort field, optionally prefixed with '-' for descending. "
        "Allowed: created_at, updated_at, due_date, priority, status, title",
    )


# ---- Sharing ----


class TaskPublicRead(BaseModel):
    """Read-only task view exposed via a public share link — no owner_id."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: datetime | None
    completed_at: datetime | None
