from uuid import UUID

from database.session import get_db

from models.resume_sections import ResumeSections

from fastapi import Depends

from sqlalchemy import select, insert, update, delete
from sqlalchemy.ext.asyncio import AsyncSession

class ResumeSectionsRepository:
  def __init__(self, db: AsyncSession):
    self.db = db

  async def insert_resume_section(self, resume_section: ResumeSections) -> ResumeSections:
    result = await self.db.execute(
      insert(ResumeSections)
      .values(
        resume_id=resume_section.resume_id,
        section_type=resume_section.section_type,
        content=resume_section.content,
        sort_order=resume_section.sort_order
      )
      .returning(ResumeSections)
    )
    return result.scalar_one()

def resume_sections_repository(
    db: AsyncSession = Depends(get_db)
) -> ResumeSectionsRepository:
  return ResumeSectionsRepository(db)