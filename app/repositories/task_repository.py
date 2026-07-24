# Place at: app/repositories/task_repository.py (replaces the existing file —
# only addition is list_for_project() at the bottom)

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task, TaskStatus
from app.schemas.task import TaskFilterParams

_SORTABLE_FIELDS = {
    "created_at": Task.created_at,
    "updated_at": Task.updated_at,
    "due_date": Task.due_date,
    "priority": Task.priority,
    "status": Task.status,
    "title": Task.title,
}


class TaskRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    def _base_query(self, owner_id: uuid.UUID) -> Select:
        return select(Task).where(Task.owner_id == owner_id)

    def _apply_filters(self, query: Select, filters: TaskFilterParams) -> Select:
        if filters.status is not None:
            query = query.where(Task.status == filters.status)
        if filters.priority is not None:
            query = query.where(Task.priority == filters.priority)
        if filters.project_id is not None:
            query = query.where(Task.project_id == filters.project_id)
        if filters.search:
            like = f"%{filters.search}%"
            query = query.where(or_(Task.title.ilike(like), Task.description.ilike(like)))
        if filters.completed is True:
            query = query.where(Task.status == TaskStatus.DONE)
        elif filters.completed is False:
            query = query.where(Task.status != TaskStatus.DONE)

        now = datetime.now(timezone.utc)
        if filters.overdue:
            query = query.where(
                Task.due_date.is_not(None),
                Task.due_date < now,
                Task.status != TaskStatus.DONE,
            )
        if filters.due_today:
            start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = start_of_day + timedelta(days=1)
            query = query.where(Task.due_date >= start_of_day, Task.due_date < end_of_day)

        return query

    def _apply_sort(self, query: Select, sort: str) -> Select:
        descending = sort.startswith("-")
        field_name = sort[1:] if descending else sort
        column = _SORTABLE_FIELDS.get(field_name, Task.created_at)
        return query.order_by(column.desc() if descending else column.asc())

    async def list_paginated(
        self, owner_id: uuid.UUID, filters: TaskFilterParams
    ) -> tuple[list[Task], int]:
        query = self._apply_filters(self._base_query(owner_id), filters)

        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar_one()

        query = self._apply_sort(query, filters.sort)
        query = query.offset((filters.page - 1) * filters.size).limit(filters.size)

        result = await self.db.execute(query)
        return list(result.scalars().all()), total

    async def get_by_id(self, task_id: uuid.UUID) -> Task | None:
        return await self.db.get(Task, task_id)

    async def create(self, *, owner_id: uuid.UUID, **fields) -> Task:
        task = Task(owner_id=owner_id, **fields)
        self.db.add(task)
        await self.db.flush()
        return task

    async def update(self, task: Task, **fields) -> Task:
        for key, value in fields.items():
            setattr(task, key, value)
        await self.db.flush()
        return task

    async def delete(self, task: Task) -> None:
        await self.db.delete(task)
        await self.db.flush()

    # ---- Sharing ----

    async def list_for_project(self, project_id: uuid.UUID) -> list[Task]:
        """No owner filter — safe here because the caller (project share view)
        has already verified the caller holds a valid token for this project_id."""
        query = select(Task).where(Task.project_id == project_id).order_by(Task.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())
