import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import ForbiddenException, NotFoundException
from app.models.project import Project
from app.repositories.project_repository import ProjectRepository
from app.schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.repo = ProjectRepository(db)

    async def _get_owned_or_raise(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> Project:
        project = await self.repo.get_by_id(project_id)
        if project is None:
            raise NotFoundException("Project not found")
        if project.owner_id != owner_id:
            raise ForbiddenException("You do not have access to this project")
        return project

    async def create(self, owner_id: uuid.UUID, data: ProjectCreate) -> Project:
        project = await self.repo.create(
            owner_id=owner_id, name=data.name, description=data.description, color=data.color
        )
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def list_for_owner(self, owner_id: uuid.UUID) -> list[Project]:
        return await self.repo.list_for_owner(owner_id)

    async def get(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> Project:
        return await self._get_owned_or_raise(project_id, owner_id)

    async def get_with_stats(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> tuple[Project, int, int]:
        project = await self._get_owned_or_raise(project_id, owner_id)
        total, completed = await self.repo.get_task_stats(project.id)
        return project, total, completed

    async def update(self, project_id: uuid.UUID, owner_id: uuid.UUID, data: ProjectUpdate) -> Project:
        project = await self._get_owned_or_raise(project_id, owner_id)
        project = await self.repo.update(project, **data.model_dump(exclude_unset=True))
        await self.db.commit()
        await self.db.refresh(project)
        return project

    async def delete(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> None:
        project = await self._get_owned_or_raise(project_id, owner_id)
        await self.repo.delete(project)
        await self.db.commit()
