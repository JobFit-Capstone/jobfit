from uuid import UUID

from fastapi import Depends
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database.session import get_db
from models.job import Job


class TargetJobRepository:
    """Jobs a user can tailor a resume to: shared postings and their own jobs."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_jobs(self, job_ids: list[UUID], user_id: UUID) -> list[Job]:
        if not job_ids:
            return []
        result = await self.db.execute(
            select(Job)
            .options(selectinload(Job.company))
            .where(Job.id.in_(job_ids))
            .where(or_(Job.user_id.is_(None), Job.user_id == user_id))
        )
        return list(result.scalars().all())


def target_job_repository(
    # Function scope closes the session when the endpoint returns, so a
    # streamed response does not hold a database connection while it runs.
    db: AsyncSession = Depends(get_db, scope="function"),
) -> TargetJobRepository:
    return TargetJobRepository(db)
