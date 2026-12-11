"""SEC-11 integration: database.py must encrypt on write and decrypt on read.

Regression coverage for the two bugs found during Phase 11 verification:
1. ``get_question_by_tracking`` returned ciphertext (``enc:v1:...``) instead
   of decrypting ``questions.body``.
2. ``add_feedback`` stored ``feedback.comment`` in plaintext.
"""
import asyncio
import os
import sqlite3
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.fernet import Fernet


def _setup_key() -> None:
    os.environ["DATABASE_ENCRYPTION_KEY"] = Fernet.generate_key().decode()


async def _run_scenario() -> None:
    from app.db.database import Database

    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "test.db"
        db = Database(db_path)
        await db.init()

        # --- questions.body: encrypted at rest, plaintext on read -----------
        await db.create_question("TRACK123", "user1", "faculty", "sensitive question text")
        # Legacy plaintext row (must pass through unchanged on read)
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "INSERT INTO questions(tracking_id, platform_user_id, domain, body, status, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?)",
            ("LEGACY1", "user1", "faculty", "legacy plaintext body", "registered",
             "2026-01-01", "2026-01-01"),
        )
        conn.commit()
        _body_row = conn.execute(
            "SELECT body FROM questions WHERE tracking_id='TRACK123'"
        ).fetchone()
        assert _body_row is not None, "question row missing"
        raw_body = _body_row[0]
        conn.close()

        assert raw_body.startswith("enc:v1:"), f"body not encrypted at rest: {raw_body[:30]!r}"
        assert "sensitive question text" not in raw_body

        got = await db.get_question_by_tracking("TRACK123", "user1")
        assert got is not None
        assert got["body"] == "sensitive question text", f"decrypt-on-read failed: {got['body']!r}"

        legacy = await db.get_question_by_tracking("LEGACY1", "user1")
        assert legacy["body"] == "legacy plaintext body"

        # --- feedback.comment: encrypted at rest ----------------------------
        await db.add_feedback("user1", "faq", "1", 1, "helpful comment text")
        conn = sqlite3.connect(str(db_path))
        _comment_row = conn.execute("SELECT comment FROM feedback").fetchone()
        assert _comment_row is not None, "feedback row missing"
        raw_comment = _comment_row[0]
        conn.close()
        assert raw_comment.startswith("enc:v1:"), f"feedback comment not encrypted: {raw_comment[:30]!r}"
        assert "helpful comment text" not in raw_comment


def test_database_encryption_integration() -> None:
    _setup_key()
    asyncio.run(_run_scenario())


if __name__ == "__main__":
    test_database_encryption_integration()
    print("SEC-11 DB integration tests passed.")