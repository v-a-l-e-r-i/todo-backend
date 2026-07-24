# Place at: app/services/project_service.py (replaces the existing file —
# additions are the jwt/datetime/settings imports and the two methods at the
# bottom: create_share_token, get_shared_project)

import uuid
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.exceptions import ForbiddenException, NotFoundException
from app.models.project import Project
from app.repositories.project_repository import ProjectRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.project import ProjectCreate, ProjectUpdate

SHARE_TOKEN_TYPE = "project_share"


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

    # ---- Sharing ----

    async def create_share_token(self, project_id: uuid.UUID, owner_id: uuid.UUID) -> str:
        """Verifies ownership, then returns a signed, self-contained link token.
        No DB row is created — the token itself carries the project_id + expiry,
        so it's verified purely by signature + exp on the way back in."""
        await self._get_owned_or_raise(project_id, owner_id)

        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.SHARE_TOKEN_EXPIRE_DAYS)
        payload = {
            "type": SHARE_TOKEN_TYPE,
            "project_id": str(project_id),
            "exp": expires_at,
        }
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

    async def get_shared_project(self, token: str) -> tuple[Project, list]:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise NotFoundException("This share link has expired")
        except jwt.InvalidTokenError:
            raise NotFoundException("This share link is invalid")

        if payload.get("type") != SHARE_TOKEN_TYPE:
            raise NotFoundException("This share link is invalid")

        try:
            project_id = uuid.UUID(payload["project_id"])
        except (KeyError, ValueError):
            raise NotFoundException("This share link is invalid")

        project = await self.repo.get_by_id(project_id)
        if project is None:
            raise NotFoundException("This share link is invalid")

        tasks = await TaskRepository(self.db).list_for_project(project_id)
        return project, tasks
