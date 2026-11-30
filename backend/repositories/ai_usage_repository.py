"""Durable chat reservations shared across workers; failures count conservatively."""

from uuid import UUID

from sqlalchemy import Engine, text

from database.session import sync_engine


class AiUsageRepository:
    def __init__(self, engine: Engine):
        self.engine = engine

    def reserve_chat(self, user_id: UUID, limit: int) -> bool:
        # A separate transaction commits before streaming/provider work starts.
        # ON CONFLICT serializes concurrent reservations for the same UTC day.
        with self.engine.begin() as db:
            row = db.execute(text("""
                INSERT INTO public.ai_usage (user_id, usage_day, chat_count)
                VALUES (:user_id, (now() AT TIME ZONE 'UTC')::date, 1)
                ON CONFLICT (user_id, usage_day) DO UPDATE
                SET chat_count = ai_usage.chat_count + 1
                WHERE ai_usage.chat_count < :limit
                RETURNING chat_count
            """), {"user_id": user_id, "limit": limit}).first()
        return row is not None


def ai_usage_repository() -> AiUsageRepository:
    return AiUsageRepository(sync_engine)
