import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120, examples=["Website Redesign"])
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, max_length=20, examples=["#4287f5"])


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=2000)
    color: str | None = Field(default=None, max_length=20)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    color: str | None
    owner_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class ProjectReadWithStats(ProjectRead):
    task_count: int = 0
    completed_task_count: int = 0
