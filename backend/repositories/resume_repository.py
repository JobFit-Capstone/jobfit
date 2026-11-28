from uuid import UUID

from database.session import get_db

from models.resume import Resume

from fastapi import Depends

from sqlalchemy import select, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

class ResumeRepository:
  def __init__(self, db: AsyncSession):
    self.db = db

  async def insert_resume(self, resume: Resume) -> Resume:
    result = await self.db.execute(
      insert(Resume)
      .values(
        user_id=resume.user_id,
        file_name=resume.file_name,
        raw_text=resume.raw_text
      )
      .returning(Resume)
    )
    return result.scalar_one()

  async def get_resume(self, resume_id: UUID, user_id: UUID) -> Resume | None:
    result = await self.db.execute(
      select(Resume)
      .where(Resume.id == resume_id)
      .where(Resume.user_id == user_id)
    )
    return result.scalar_one_or_none()

  async def get_resumes_by_user(self, user_id: UUID) -> list[Resume]:
    result = await self.db.execute(
      select(Resume)
      .where(Resume.user_id == user_id)
      .order_by(Resume.created_at.desc())
    )
    return list(result.scalars().all())

  async def lock_owned_resume(self, resume_id: UUID, user_id: UUID) -> Resume | None:
    result = await self.db.execute(
      select(Resume)
      .where(Resume.id == resume_id, Resume.user_id == user_id)
      .with_for_update()
    )
    return result.scalar_one_or_none()

  async def lock_owned_resume_for_upload(self, resume_id: UUID, user_id: UUID) -> Resume | None:
    # NO KEY UPDATE serializes uploads and blocks deletion, while allowing the
    # Storage trigger's KEY SHARE check on its separate database connection.
    result = await self.db.execute(
      select(Resume)
      .where(Resume.id == resume_id, Resume.user_id == user_id)
      .with_for_update(key_share=True)
    )
    return result.scalar_one_or_none()

  async def share_lock_owned_resume(self, resume_id: UUID, user_id: UUID) -> Resume | None:
    # KEY SHARE keeps the row from being deleted until commit, so a reference
    # written in this transaction cannot fail its foreign key check.
    result = await self.db.execute(
      select(Resume)
      .where(Resume.id == resume_id, Resume.user_id == user_id)
      .with_for_update(read=True, key_share=True)
    )
    return result.scalar_one_or_none()

  async def delete_resume(self, resume_id: UUID, user_id: UUID) -> bool:
    # resume_sections.resume_id is ON DELETE CASCADE, so the database removes the sections
    result = await self.db.execute(
      delete(Resume)
      .where(Resume.id == resume_id)
      .where(Resume.user_id == user_id)
    )
    return result.rowcount > 0

def resume_repository(
    db: AsyncSession = Depends(get_db, scope="function")
) -> ResumeRepository:
  return ResumeRepository(db)

def function_scoped_resume_repository(
    # Closes the session when the endpoint returns instead of after the
    # response, so a streamed response does not hold a database connection.
    db: AsyncSession = Depends(get_db, scope="function")
) -> ResumeRepository:
  return ResumeRepository(db)
