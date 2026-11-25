"""Shared synchronous and asynchronous database sessions."""

from collections.abc import AsyncGenerator, Generator

import models  # noqa: F401 -- register every model with the mapper
from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import settings


def _database_url_for_driver(driver: str, url: str | None = None) -> str:
    parsed_url = make_url(url or settings.database_url)
    # SQLAlchemy passes URL query options as keyword arguments. asyncpg calls
    # this option "ssl", while Supabase's connection strings use "sslmode".
    if driver == "asyncpg" and "sslmode" in parsed_url.query:
        query = dict(parsed_url.query)
        query["ssl"] = query.pop("sslmode")
        parsed_url = parsed_url.set(query=query)
    return parsed_url.set(drivername=f"postgresql+{driver}").render_as_string(
        hide_password=False
    )


def make_engine(url: str | None = None) -> Engine:
    """Create a synchronous psycopg engine for job ingestion and queries."""
    return create_engine(
        _database_url_for_driver("psycopg", url), pool_pre_ping=True, hide_parameters=True
    )


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


sync_engine = make_engine()
SyncSessionLocal = make_session_factory(sync_engine)

async_engine = create_async_engine(
    _database_url_for_driver("asyncpg"), pool_pre_ping=True, hide_parameters=True
)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)


def get_sync_db() -> Generator[Session, None, None]:
    with SyncSessionLocal() as session:
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
