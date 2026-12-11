"""SQLite-based persistent FSM storage (OBS-04).

Drop-in replacement for ``aiogram.fsm.storage.memory.MemoryStorage`` that
persists FSM state + data in an existing aiosqlite database instead of
volatile in-memory dicts, so in-progress user flows survive a bot restart.

Uses no new dependencies — reuses aiosqlite.
"""
from __future__ import annotations

import json
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import aiosqlite

from aiogram.fsm.storage.base import BaseEventIsolation, BaseStorage, StorageKey
from aiogram.fsm.state import State


class SqliteStorage(BaseStorage):
    """FSM storage backed by an aiosqlite database file."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = str(db_path)
        self._event_isolation: BaseEventIsolation | None = None

    async def _connect(self) -> aiosqlite.Connection:
        conn = await aiosqlite.connect(self.db_path)
        conn.row_factory = aiosqlite.Row
        await conn.execute(
            """
            CREATE TABLE IF NOT EXISTS fsm_state (
                storage_key TEXT PRIMARY KEY,
                state_value TEXT,
                data_value TEXT
            )
            """
        )
        return conn

    async def _ensure_schema(self) -> None:
        """Create the fsm_state table if missing (called lazily before each op)."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS fsm_state (
                    storage_key TEXT PRIMARY KEY,
                    state_value TEXT,
                    data_value TEXT
                )
                """
            )
            await db.commit()

    @staticmethod
    def _key_str(key: StorageKey) -> str:
        return json.dumps(
            {
                "bot_id": key.bot_id,
                "chat_id": key.chat_id,
                "user_id": key.user_id,
                "thread_id": key.thread_id,
                "business_connection_id": key.business_connection_id,
                "destiny": key.destiny,
            },
            sort_keys=True,
        )

    @staticmethod
    def _state_str(state: Any) -> str | None:
        """Serialize a state exactly like aiogram's own RedisStorage does."""
        if state is None:
            return None
        if isinstance(state, State):
            return state.state
        return str(state)

    @staticmethod
    def _parse_state(value: str | None) -> str | None:
        return value

    async def set_state(self, key: StorageKey, state: Any = None) -> None:
        state_value = self._state_str(state)
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO fsm_state(storage_key, state_value)
                VALUES (?, ?)
                ON CONFLICT(storage_key) DO UPDATE SET state_value=excluded.state_value
                """,
                (self._key_str(key), state_value),
            )
            await db.commit()

    async def get_state(self, key: StorageKey) -> str | None:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT state_value FROM fsm_state WHERE storage_key=?",
                (self._key_str(key),),
            )
            row = await cur.fetchone()
            if row is None or row["state_value"] is None:
                return None
            return self._parse_state(row["state_value"])

    async def set_data(self, key: StorageKey, data: Mapping[str, Any]) -> None:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO fsm_state(storage_key, data_value)
                VALUES (?, ?)
                ON CONFLICT(storage_key) DO UPDATE SET data_value=excluded.data_value
                """,
                (self._key_str(key), json.dumps(dict(data))),
            )
            await db.commit()

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        await self._ensure_schema()
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT data_value FROM fsm_state WHERE storage_key=?",
                (self._key_str(key),),
            )
            row = await cur.fetchone()
            if row is None or row["data_value"] is None:
                return {}
            try:
                return json.loads(row["data_value"])
            except Exception:
                return {}

    @property
    def event_isolation(self) -> BaseEventIsolation | None:
        return self._event_isolation

    @event_isolation.setter
    def event_isolation(self, value: BaseEventIsolation | None) -> None:
        self._event_isolation = value

    @asynccontextmanager
    async def lock(self, key: StorageKey) -> AsyncGenerator[None, None]:
        yield None

    async def close(self) -> None:
        """No persistent connection to close (aiosqlite opens per-call)."""
        return None


def _make_isolation() -> BaseEventIsolation:
    """Build the default in-memory isolation aiogram expects (no-ops)."""

    class _NoopIsolation(BaseEventIsolation):
        @asynccontextmanager
        async def lock(self, key: StorageKey) -> AsyncGenerator[None, None]:
            yield None

        async def close(self) -> None:
            pass

    return _NoopIsolation()