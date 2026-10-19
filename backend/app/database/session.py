"""Database configuration shared by the API and command-line scripts."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config.settings import get_database_url


def database_url() -> str:
    return get_database_url()


def make_engine(url: str | None = None) -> Engine:
    return create_engine(url or database_url(), pool_pre_ping=True)


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    engine = make_engine()
    factory = make_session_factory(engine)
    try:
        with factory() as session:
            yield session
    finally:
        engine.dispose()
