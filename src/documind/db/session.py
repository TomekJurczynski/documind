"""Async database engine and session factory."""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from documind.config import Settings


def create_engine(settings: Settings) -> AsyncEngine:
    """Create the async engine; no connection is opened yet.

    Args:
        settings: Application settings with the database URL.

    Returns:
        Async SQLAlchemy engine.
    """
    return create_async_engine(settings.database_url, pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create a factory of sessions bound to the engine.

    Args:
        engine: Engine used by the sessions.

    Returns:
        Session factory that keeps objects usable after commit.
    """
    return async_sessionmaker(engine, expire_on_commit=False)
