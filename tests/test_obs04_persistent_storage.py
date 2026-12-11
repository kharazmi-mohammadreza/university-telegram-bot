"""OBS-04: Persistent SqliteStorage FSM storage (replaces volatile MemoryStorage)."""
import asyncio
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aiogram.fsm.storage.base import StorageKey
from aiogram.fsm.state import StatesGroup, State

from app.middlewares.sqlite_storage import SqliteStorage


class TestStates(StatesGroup):
    step_a = State()
    step_b = State()


def _key() -> StorageKey:
    return StorageKey(bot_id=1, chat_id=10, user_id=20, thread_id=None)


def _run(coro):
    """Run a coroutine in a fresh event loop (portable across Python versions)."""
    return asyncio.run(coro)


def test_state_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "fsm.db"
        storage = SqliteStorage(db)
        k = _key()
        _run(storage.set_state(k, TestStates.step_a))
        got = _run(storage.get_state(k))
        assert got == TestStates.step_a


def test_data_roundtrip() -> None:
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "fsm.db"
        storage = SqliteStorage(db)
        k = _key()
        _run(storage.set_data(k, {"domain": "faculty", "n": 7}))
        got = _run(storage.get_data(k))
        assert got == {"domain": "faculty", "n": 7}


def test_persistence_across_instances() -> None:
    """State written by one SqliteStorage instance must be readable by another
    (proof it is NOT in-memory volatile state)."""
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "fsm.db"
        s1 = SqliteStorage(db)
        k = _key()
        _run(s1.set_data(k, {"x": 1}))
        _run(s1.set_state(k, TestStates.step_b))

        s2 = SqliteStorage(db)  # brand-new instance, same file
        got_data = _run(s2.get_data(k))
        got_state = _run(s2.get_state(k))
        assert got_data == {"x": 1}
        assert got_state == TestStates.step_b


def test_default_empty() -> None:
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "fsm.db"
        storage = SqliteStorage(db)
        k = _key()
        assert _run(storage.get_data(k)) == {}
        assert _run(storage.get_state(k)) is None


if __name__ == "__main__":
    test_state_roundtrip()
    test_data_roundtrip()
    test_persistence_across_instances()
    test_default_empty()
    print("OBS-04 tests passed.")