from database.session import get_db

from models.skill import Skill

from fastapi import Depends

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

class SkillRepository:
  def __init__(self, db: AsyncSession):
    self.db = db

  async def get_or_create_skills(self, names: list[str]) -> list[Skill]:
    # A bulk insert with an empty parameter list is an error, so skip the round trip
    if not names:
      return []

    # Sorted so concurrent uploads lock rows in the same order and can't deadlock
    unique_names = sorted(set(names))

    # RETURNING only yields newly inserted rows, so fetch the full set afterward
    await self.db.execute(
      insert(Skill)
      .values([{"name": name} for name in unique_names])
      .on_conflict_do_nothing(index_elements=[Skill.name])
    )

    result = await self.db.scalars(
      select(Skill)
      .where(Skill.name.in_(unique_names))
    )
    return list(result.all())

def skill_repository(
    db: AsyncSession = Depends(get_db, scope="function"),
  ) -> SkillRepository:
  return SkillRepository(db)
