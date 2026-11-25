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

  async def insert_resume_sections(self, resume_sections: list[ResumeSections]) -> list[ResumeSections]:
    # A bulk insert with an empty parameter list is an error, so skip the round trip
    if not resume_sections:
      return []

    result = await self.db.scalars(
      insert(ResumeSections)
      .returning(ResumeSections, sort_by_parameter_order=True),
      [
        {
          "resume_id": resume_section.resume_id,
          "section_type": resume_section.section_type,
          "content": resume_section.content,
          "sort_order": resume_section.sort_order
        }
        for resume_section in resume_sections
      ]
    )
    return list(result.all())

  async def get_resume_sections(self, resume_id: UUID) -> list[ResumeSections]:
    result = await self.db.execute(
      select(ResumeSections)
      .where(ResumeSections.resume_id == resume_id)
      .order_by(ResumeSections.sort_order)
    )
    return list(result.scalars().all())

  async def delete_resume_sections(self, resume_id: UUID) -> int:
    result = await self.db.execute(
      delete(ResumeSections)
      .where(ResumeSections.resume_id == resume_id)
    )
    return result.rowcount

def resume_sections_repository(
    db: AsyncSession = Depends(get_db, scope="function")
) -> ResumeSectionsRepository:
  return ResumeSectionsRepository(db)
