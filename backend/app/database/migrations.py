"""Safe, idempotent schema migration for the Step 9 memory columns.

SQLite has no ``ADD COLUMN IF NOT EXISTS``, so inspect the table and add each
missing column. Existing rows keep their data; new columns use safe defaults.
Runs inside the caller's transaction (``init_db``), so no explicit commit.
"""
from __future__ import annotations

import logging

from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncConnection

logger = logging.getLogger("studyx.db.migrations")

_ADD_COLUMNS: list[tuple[str, str, str]] = [
    ("agent_memories", "memory_type", "VARCHAR(30) NOT NULL DEFAULT 'interaction'"),
    ("agent_memories", "subject", "VARCHAR(100) NOT NULL DEFAULT ''"),
    ("agent_memories", "source", "VARCHAR(30) NOT NULL DEFAULT 'manual'"),
    ("agent_memories", "enabled", "BOOLEAN NOT NULL DEFAULT 1"),
    ("agent_memories", "last_used_at", "DATETIME"),
    ("agent_memories", "updated_at", "DATETIME"),
    ("user_profiles", "personalization_enabled", "BOOLEAN NOT NULL DEFAULT 1"),
]

_ADD_INDEXES: list[str] = [
    "CREATE INDEX IF NOT EXISTS ix_agent_memories_user_type "
    "ON agent_memories (user_id, memory_type, enabled)",
    "CREATE INDEX IF NOT EXISTS ix_agent_memories_user_updated "
    "ON agent_memories (user_id, updated_at)",
]


async def _existing_columns(conn: AsyncConnection, table: str) -> set[str] | None:
    def _read(sync_conn) -> set[str] | None:
        inspector = inspect(sync_conn)
        if not inspector.has_table(table):
            return None
        return {column["name"] for column in inspector.get_columns(table)}

    return await conn.run_sync(_read)


async def migrate_schema(conn: AsyncConnection) -> None:
    """Add Step 9 columns/indexes when missing. Safe to run on every startup."""
    for table, column, ddl in _ADD_COLUMNS:
        try:
            columns = await _existing_columns(conn, table)
            if columns is None or column in columns:
                continue
            await conn.execute(text(f'ALTER TABLE "{table}" ADD COLUMN "{column}" {ddl}'))
            logger.info("Added column %s.%s", table, column)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Migration for %s.%s failed: %s", table, column, exc)

    for statement in _ADD_INDEXES:
        try:
            await conn.execute(text(statement))
        except Exception as exc:  # noqa: BLE001
            logger.exception("Index migration failed: %s", exc)
