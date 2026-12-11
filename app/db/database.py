"""SQLite persistence (aiosqlite). Local-first; schema supports FAQ, questions, users, audit.

SEC-11: Sensitive free-text fields (questions.body, feedback.comment) are
encrypted at rest with Fernet symmetric encryption when DATABASE_ENCRYPTION_KEY
is configured. Encrypted values are stored with a `enc:v1:` prefix so plaintext
legacy rows keep working and can be migrated lazily.
"""
from __future__ import annotations

import os
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import aiosqlite

# --- SEC-11 field encryption -------------------------------------------------
_ENC_PREFIX = "enc:v1:"


def _fernet():
    """Return a Fernet instance if a key is configured, else None."""
    try:
        from cryptography.fernet import Fernet
    except ImportError:
        return None
    key = os.getenv("DATABASE_ENCRYPTION_KEY", "").strip()
    if not key:
        return None
    try:
        return Fernet(key.encode())
    except Exception:
        return None


def _encrypt(value: Optional[str]) -> Optional[str]:
    """Encrypt a text value; no-op when no key is configured."""
    if value is None:
        return None
    f = _fernet()
    if f is None:
        return value
    return _ENC_PREFIX + f.encrypt(value.encode()).decode()


def _decrypt(value: Optional[str]) -> Optional[str]:
    """Decrypt a value if it carries the encryption prefix, else return as-is."""
    if value is None or not value.startswith(_ENC_PREFIX):
        return value
    f = _fernet()
    if f is None:
        return value
    try:
        return f.decrypt(value[len(_ENC_PREFIX):].encode()).decode()
    except Exception:
        return "<undecryptable>"


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform_user_id TEXT NOT NULL UNIQUE,
    username TEXT,
    full_name TEXT,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS faq_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    subcategory TEXT,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    source_ref TEXT,
    source_path TEXT,
    status TEXT NOT NULL DEFAULT 'approved',
    keywords TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_id TEXT NOT NULL UNIQUE,
    platform_user_id TEXT NOT NULL,
    domain TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'registered',
    expert_note TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform_user_id TEXT NOT NULL,
    target_type TEXT NOT NULL,
    target_id TEXT,
    helpful INTEGER,
    comment TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_faq_category ON faq_items(category);
CREATE INDEX IF NOT EXISTS idx_faq_status ON faq_items(status);
CREATE INDEX IF NOT EXISTS idx_questions_user ON questions(platform_user_id);
CREATE INDEX IF NOT EXISTS idx_questions_tracking ON questions(tracking_id);
"""


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: Path):
        self.db_path = db_path

    async def init(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.executescript(SCHEMA)
            await db.commit()

    async def upsert_user(self, platform_user_id: str, username: str | None, full_name: str | None) -> None:
        now = _utcnow()
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO users(platform_user_id, username, full_name, role, created_at, updated_at)
                VALUES (?, ?, ?, 'user', ?, ?)
                ON CONFLICT(platform_user_id) DO UPDATE SET
                    username=excluded.username,
                    full_name=excluded.full_name,
                    updated_at=excluded.updated_at
                """,
                (platform_user_id, username, full_name, now, now),
            )
            await db.commit()

    async def faq_count(self) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute("SELECT COUNT(*) FROM faq_items WHERE status='approved'")
            row = await cur.fetchone()
            return int(row[0] or 0)

    async def seed_faq(self, items: list[dict[str, Any]]) -> int:
        if not items:
            return 0
        now = _utcnow()
        inserted = 0
        async with aiosqlite.connect(self.db_path) as db:
            for it in items:
                cur = await db.execute(
                    """
                    INSERT INTO faq_items(category, subcategory, question, answer, source_ref, source_path, status, keywords, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, 'approved', ?, ?, ?)
                    """,
                    (
                        it.get("category", "عمومی"),
                        it.get("subcategory"),
                        it["question"],
                        it["answer"],
                        it.get("source_ref"),
                        it.get("source_path"),
                        it.get("keywords"),
                        now,
                        now,
                    ),
                )
                if cur.rowcount:
                    inserted += cur.rowcount
            await db.commit()
        return inserted

    async def list_faq_categories(self) -> list[str]:
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                "SELECT DISTINCT category FROM faq_items WHERE status='approved' ORDER BY category"
            )
            rows = await cur.fetchall()
            return [r[0] for r in rows]

    async def list_faq_by_category(self, category: str, limit: int = 20) -> list[dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """
                SELECT id, category, subcategory, question, answer, source_ref, source_path
                FROM faq_items WHERE status='approved' AND category=?
                ORDER BY id LIMIT ?
                """,
                (category, limit),
            )
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def get_faq(self, faq_id: int) -> dict[str, Any] | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """
                SELECT id, category, subcategory, question, answer, source_ref, source_path
                FROM faq_items WHERE id=? AND status='approved'
                """,
                (faq_id,),
            )
            row = await cur.fetchone()
            return dict(row) if row else None

    async def search_faq(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        q = (query or "").strip()
        if not q:
            return []
        like = f"%{q}%"
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """
                SELECT id, category, question, answer, source_ref
                FROM faq_items
                WHERE status='approved' AND (question LIKE ? OR answer LIKE ? OR IFNULL(keywords,'') LIKE ?)
                ORDER BY id DESC LIMIT ?
                """,
                (like, like, like, limit),
            )
            rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def create_question(self, tracking_id: str, platform_user_id: str, domain: str, body: str) -> int:
        now = _utcnow()
        async with aiosqlite.connect(self.db_path) as db:
            cur = await db.execute(
                """
                INSERT INTO questions(tracking_id, platform_user_id, domain, body, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'registered', ?, ?)
                """,
                (tracking_id, platform_user_id, domain, _encrypt(body), now, now),
            )
            await db.commit()
            return int(cur.lastrowid)

    async def get_question_by_tracking(self, tracking_id: str, platform_user_id: str | None = None) -> dict[str, Any] | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if platform_user_id:
                cur = await db.execute(
                    "SELECT * FROM questions WHERE tracking_id=? AND platform_user_id=?",
                    (tracking_id, platform_user_id),
                )
            else:
                cur = await db.execute("SELECT * FROM questions WHERE tracking_id=?", (tracking_id,))
            row = await cur.fetchone()
            if not row:
                return None
            result = dict(row)
            # SEC-11: stored body is encrypted (enc:v1:) when a key is set;
            # decrypt before returning so callers never see ciphertext.
            result["body"] = _decrypt(result.get("body"))
            if result.get("expert_note") is not None:
                result["expert_note"] = _decrypt(result.get("expert_note"))
            return result

    async def add_feedback(self, platform_user_id: str, target_type: str, target_id: str | None, helpful: int | None, comment: str | None) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO feedback(platform_user_id, target_type, target_id, helpful, comment, created_at) VALUES (?,?,?,?,?,?)",
                (platform_user_id, target_type, target_id, helpful, _encrypt(comment), _utcnow()),
            )
            await db.commit()
