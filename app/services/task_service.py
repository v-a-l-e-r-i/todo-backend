import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.task import Task, TaskStatus
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreate, TaskFilterParams, TaskMove, TaskStatusUpdate, TaskUpdate


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = TaskRepository(db)
        self.projects = ProjectRepository(db)

    async def _get_owned_or_raise(self, task_id: uuid.UUID, owner_id: uuid.UUID) -> Task:
        task = await self.repo.get_by_id(task_id)
        if task is None:
            raise NotFoundException("Task not found")
        if task.owner_id != owner_id:
            raise ForbiddenException("You do not have access to this task")
        return task

    async def _validate_project_ownership(self, project_id: uuid.UUID | None, owner_id: uuid.UUID) -> None:
        if project_id is None:
            return
        project = await self.projects.get_by_id(project_id)
        if project is None:
            raise ValidationException("The specified project does not exist")
        if project.owner_id != owner_id:
            raise ForbiddenException("You do not have access to that project")

    @staticmethod
    def _completed_at_for_status(status: TaskStatus) -> datetime | None:
        return datetime.now(timezone.utc) if status == TaskStatus.DONE else None

    async def create(self, owner_id: uuid.UUID, data: TaskCreate) -> Task:
        await self._validate_project_ownership(data.project_id, owner_id)
        fields = data.model_dump()
        fields["completed_at"] = self._completed_at_for_status(data.status)
        task = await self.repo.create(owner_id=owner_id, **fields)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def list_paginated(self, owner_id: uuid.UUID, filters: TaskFilterParams):
        return await self.repo.list_paginated(owner_id, filters)

    async def get(self, task_id: uuid.UUID, owner_id: uuid.UUID) -> Task:
        return await self._get_owned_or_raise(task_id, owner_id)

    async def update(self, task_id: uuid.UUID, owner_id: uuid.UUID, data: TaskUpdate) -> Task:
        task = await self._get_owned_or_raise(task_id, owner_id)
        fields = data.model_dump(exclude_unset=True)
        if "status" in fields:
            fields["completed_at"] = self._completed_at_for_status(fields["status"])
        task = await self.repo.update(task, **fields)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def set_status(self, task_id: uuid.UUID, owner_id: uuid.UUID, data: TaskStatusUpdate) -> Task:
        task = await self._get_owned_or_raise(task_id, owner_id)
        task = await self.repo.update(
            task, status=data.status, completed_at=self._completed_at_for_status(data.status)
        )
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def move(self, task_id: uuid.UUID, owner_id: uuid.UUID, data: TaskMove) -> Task:
        task = await self._get_owned_or_raise(task_id, owner_id)
        await self._validate_project_ownership(data.project_id, owner_id)
        task = await self.repo.update(task, project_id=data.project_id)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def delete(self, task_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        task = await self._get_owned_or_raise(task_id, owner_id)
        await self.repo.delete(task)
        await self.db.commit()
