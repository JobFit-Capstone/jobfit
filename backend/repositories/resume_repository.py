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

def resume_repository(
    db: AsyncSession = Depends(get_db)
) -> ResumeRepository:
  return ResumeRepository(db)