from uuid import UUID

from database.session import get_db

from models.profiles import Profile

from fastapi import Depends

from sqlalchemy import func, select, insert, delete, update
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

  async def update_profile(self, profile_id: UUID, values: dict[str, str | None]) -> Profile | None:
    # populate_existing refreshes a Profile already loaded in this session
    result = await self.db.execute(
      update(Profile)
      .where(Profile.id == profile_id)
      .values(**values, updated_at=func.now())
      .returning(Profile)
      .execution_options(populate_existing=True)
    )
    return result.scalar_one_or_none()

  async def set_active_resume(self, profile_id: UUID, resume_id: UUID) -> bool:
    result = await self.db.execute(
      update(Profile)
      .where(Profile.id == profile_id)
      .values(active_resume_id=resume_id)
    )
    return result.rowcount > 0

def profile_repository(
    db: AsyncSession = Depends(get_db, scope="function")
) -> ProfileRepository:
  return ProfileRepository(db)