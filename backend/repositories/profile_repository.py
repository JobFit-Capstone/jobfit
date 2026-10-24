from uuid import UUID

from database.session import get_db

from models.profiles import Profile

from fastapi import Depends

from sqlalchemy import select, insert, delete, update
from sqlalchemy.ext.asyncio import AsyncSession

class ProfileRepository:
  def __init__(self, db: AsyncSession):
    self.db = db

  async def get_profile(self, profile_id: UUID) -> Profile | None:
    result = await self.db.execute(
      select(Profile)
      .where(Profile.id == profile_id)
      .limit(1)
    )
    return result.scalar_one_or_none()

def profile_repository(
    db: AsyncSession = Depends(get_db)
) -> ProfileRepository:
  return ProfileRepository(db)