"""
Seed script -- creates a demo user with a couple of projects and tasks so the
API has something to show immediately after setup.

Usage:
    python seed.py
"""
import asyncio
from datetime import datetime, timedelta, timezone

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.project import Project
from app.models.task import Task, TaskPriority, TaskStatus
from app.models.user import User

DEMO_EMAIL = "demo@example.com"
DEMO_USERNAME = "demo"
DEMO_PASSWORD = "DemoPass123!"


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        from sqlalchemy import select

        existing = (
            await db.execute(select(User).where(User.email == DEMO_EMAIL))
        ).scalar_one_or_none()
        if existing:
            print(f"Demo user already exists ({DEMO_EMAIL}); skipping seed.")
            return

        user = User(
            username=DEMO_USERNAME,
            email=DEMO_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
        )
        db.add(user)
        await db.flush()

        work_project = Project(
            owner_id=user.id,
            name="Work",
            description="Tasks related to my day job",
            color="#4287f5",
        )
        personal_project = Project(
            owner_id=user.id,
            name="Personal",
            description="Personal errands and goals",
            color="#34c759",
        )
        db.add_all([work_project, personal_project])
        await db.flush()

        now = datetime.now(timezone.utc)
        tasks = [
            Task(
                owner_id=user.id,
                project_id=work_project.id,
                title="Prepare quarterly report",
                description="Pull numbers from last quarter and draft the summary slides",
                status=TaskStatus.IN_PROGRESS,
                priority=TaskPriority.HIGH,
                due_date=now + timedelta(days=3),
            ),
            Task(
                owner_id=user.id,
                project_id=work_project.id,
                title="Review pull requests",
                status=TaskStatus.TODO,
                priority=TaskPriority.MEDIUM,
                due_date=now + timedelta(days=1),
            ),
            Task(
                owner_id=user.id,
                project_id=personal_project.id,
                title="Book dentist appointment",
                status=TaskStatus.TODO,
                priority=TaskPriority.LOW,
            ),
            Task(
                owner_id=user.id,
                project_id=None,
                title="Read one chapter of a book",
                status=TaskStatus.DONE,
                priority=TaskPriority.LOW,
                completed_at=now - timedelta(hours=2),
            ),
        ]
        db.add_all(tasks)
        await db.commit()

        print("Seed complete:")
        print(f"  demo user  -> email: {DEMO_EMAIL}  password: {DEMO_PASSWORD}")
        print(f"  projects   -> {work_project.name}, {personal_project.name}")
        print(f"  tasks      -> {len(tasks)} created")


if __name__ == "__main__":
    asyncio.run(seed())
