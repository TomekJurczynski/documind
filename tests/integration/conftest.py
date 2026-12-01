"""Integration tests run against a separate database on the configured Postgres server."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import URL, make_url, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from documind.config import Settings, get_settings

TEST_DATABASE = "documind_test"
ALEMBIC_INI = Path(__file__).parents[2] / "alembic.ini"


async def prepare_database(server_url: URL, test_url: URL) -> None:
    """Create the test database if missing and empty its schema."""
    server = create_async_engine(server_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    async with server.connect() as connection:
        exists = await connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DATABASE}
        )
        if not exists:
            await connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    await server.dispose()

    # Leftovers from another branch would make alembic fail on an unknown revision.
    database = create_async_engine(test_url, poolclass=NullPool)
    async with database.begin() as connection:
        await connection.execute(text("DROP SCHEMA public CASCADE"))
        await connection.execute(text("CREATE SCHEMA public"))
    await database.dispose()


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """URL of the empty test database; alembic and Settings point at it too."""
    server_url = make_url(Settings().database_url)
    test_url = server_url.set(database=TEST_DATABASE)
    if server_url.database == TEST_DATABASE:
        server_url = server_url.set(database="postgres")
    url = test_url.render_as_string(hide_password=False)

    asyncio.run(prepare_database(server_url, test_url))
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", url)
        get_settings.cache_clear()
        yield url
    get_settings.cache_clear()


@pytest.fixture(scope="session")
def alembic_config(database_url: str) -> Config:
    return Config(str(ALEMBIC_INI))


@pytest.fixture(scope="session")
def migrated_database(database_url: str, alembic_config: Config) -> str:
    command.upgrade(alembic_config, "head")
    return database_url


@pytest.fixture
async def session(migrated_database: str) -> AsyncIterator[AsyncSession]:
    """Session inside a transaction that is rolled back after the test."""
    engine = create_async_engine(migrated_database, poolclass=NullPool)
    async with engine.connect() as connection:
        transaction = await connection.begin()
        async with AsyncSession(
            bind=connection, expire_on_commit=False, join_transaction_mode="create_savepoint"
        ) as db_session:
            yield db_session
        await transaction.rollback()
    await engine.dispose()
