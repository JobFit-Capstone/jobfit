from uuid import UUID

from database.session import get_db

from models.resume_skill import ResumeSkill

from fastapi import Depends

from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

class ResumeSkillsRepository:
  def __init__(self, db: AsyncSession):
    self.db = db

  async def insert_resume_skills(self, resume_id: UUID, skill_ids: list[int]) -> list[ResumeSkill]:
    # A bulk insert with an empty parameter list is an error, so skip the round trip
    if not skill_ids:
      return []

    result = await self.db.scalars(
      insert(ResumeSkill)
      .returning(ResumeSkill),
      [{"resume_id": resume_id, "skill_id": skill_id} for skill_id in skill_ids]
    )
    return list(result.all())

def resume_skills_repository(
    db: AsyncSession = Depends(get_db, scope="function"),
  ) -> ResumeSkillsRepository:
  return ResumeSkillsRepository(db)
