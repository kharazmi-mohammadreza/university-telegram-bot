#!/usr/bin/env python3
"""Backup script for University Smart Helpdesk Bot (SEC-14).

Creates a timestamped backup of:
  - .env (environment configuration)
  - data/helpdesk.db (SQLite database)
  - app.log (application logs)

Backups are written to a backups/ directory with strict file permissions.
"""
from __future__ import annotations

import shutil
import os
import stat
from datetime import datetime, timezone
from pathlib import Path

# Project root is the parent of scripts/ directory.
BASE_DIR = Path(__file__).resolve().parent.parent
BACKUP_DIR = BASE_DIR / "backups"
ENV_FILE = BASE_DIR / ".env"
DB_FILE = BASE_DIR / "data" / "helpdesk.db"
LOG_FILE = BASE_DIR / "app.log"

# Files to back up (relative paths from project root).
BACKUP_SOURCES = [
    (".env", ENV_FILE),
    ("data/helpdesk.db", DB_FILE),
    ("app.log", LOG_FILE),
]


def _secure_permissions(path: Path) -> None:
    """Set file permissions to 600 (owner read/write only)."""
    try:
        os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        # Windows may not support chmod bits fully; ignore gracefully.
        pass


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def backup() -> list[str]:
    """Run the backup and return list of created backup file paths."""
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    # Restrict backup directory itself.
    _secure_permissions(BACKUP_DIR)

    timestamp = _utcnow()
    created: list[str] = []

    for name, src in BACKUP_SOURCES:
        if not src.exists():
            print(f"[SKIP] {src} does not exist")
            continue
        dst = BACKUP_DIR / f"{timestamp}_{name.replace('/', '_')}"
        shutil.copy2(src, dst)
        _secure_permissions(dst)
        created.append(str(dst))
        print(f"[OK] Backed up {name} -> {dst}")

    return created


if __name__ == "__main__":
    created = backup()
    if created:
        print(f"\nBackup complete: {len(created)} file(s) in {BACKUP_DIR}")
    else:
        print("\nBackup complete: no files were backed up.")