import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.project import Project
from app.models.task import Task, TaskStatus


class ProjectRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, *, owner_id: uuid.UUID, name: str, description: str | None, color: str | None) -> Project:
        project = Project(owner_id=owner_id, name=name, description=description, color=color)
        self.db.add(project)
        await self.db.flush()
        return project

    async def get_by_id(self, project_id: uuid.UUID) -> Project | None:
        return await self.db.get(Project, project_id)

    async def list_for_owner(self, owner_id: uuid.UUID) -> list[Project]:
        result = await self.db.execute(
            select(Project).where(Project.owner_id == owner_id).order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_task_stats(self, project_id: uuid.UUID) -> tuple[int, int]:
        result = await self.db.execute(
            select(
                func.count(Task.id),
                func.count(Task.id).filter(Task.status == TaskStatus.DONE),
            ).where(Task.project_id == project_id)
        )
        total, completed = result.one()
        return total or 0, completed or 0

    async def update(self, project: Project, **fields) -> Project:
        # Callers pass model_dump(exclude_unset=True), so every key here was
        # explicitly provided by the client -- including intentional nulls
        # (e.g. clearing description/color) -- and should be applied as-is.
        for key, value in fields.items():
            setattr(project, key, value)
        await self.db.flush()
        return project

    async def delete(self, project: Project) -> None:
        await self.db.delete(project)
        await self.db.flush()
