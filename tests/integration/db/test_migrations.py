import asyncio
from typing import Any

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Connection, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from documind.db.models import Base

TABLES = {"documents", "invoices", "contracts", "chunks", "llm_calls"}


def run_on(url: str, action: Any) -> Any:
    async def main() -> Any:
        engine = create_async_engine(url, poolclass=NullPool)
        async with engine.connect() as connection:
            result = await connection.run_sync(action)
        await engine.dispose()
        return result

    return asyncio.run(main())


def schema_objects(connection: Connection) -> tuple[set[str], set[str], dict[str, str]]:
    tables = connection.scalars(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
    ).all()
    extensions = connection.scalars(text("SELECT extname FROM pg_extension")).all()
    indexes = connection.execute(
        text("SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'public'")
    ).all()
    return set(tables) - {"alembic_version"}, set(extensions), {r[0]: r[1] for r in indexes}


def test_upgrade_creates_extension_tables_and_search_indexes(migrated_database: str) -> None:
    tables, extensions, indexes = run_on(migrated_database, schema_objects)

    assert tables == TABLES
    assert "vector" in extensions
    assert "USING hnsw (embedding vector_cosine_ops)" in indexes["ix_chunks_embedding"]
    assert "USING gin (tsv)" in indexes["ix_chunks_tsv"]


def test_models_match_migrations(migrated_database: str) -> None:
    def diff(connection: Connection) -> list[Any]:
        context = MigrationContext.configure(connection, opts={"compare_type": True})
        return list(compare_metadata(context, Base.metadata))

    assert run_on(migrated_database, diff) == []


def test_downgrade_removes_everything_and_can_be_reapplied(
    migrated_database: str, alembic_config: Config
) -> None:
    command.downgrade(alembic_config, "base")
    tables, extensions, _ = run_on(migrated_database, schema_objects)
    assert tables == set()
    assert "vector" not in extensions

    command.upgrade(alembic_config, "head")
    tables, _, _ = run_on(migrated_database, schema_objects)
    assert tables == TABLES
