"""Application configuration. Loads from environment/.env; no secrets in code."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_admin_ids(raw: str) -> list[int]:
    ids: list[int] = []
    for part in (raw or "").replace(";", ",").split(","):
        part = part.strip()
        if part.isdigit() or (part.startswith("-") and part[1:].isdigit()):
            ids.append(int(part))
    return ids


@dataclass(frozen=True)
class Settings:
    bot_token: str = field(default_factory=lambda: os.getenv("BOT_TOKEN", "").strip())
    admin_ids: list[int] = field(default_factory=lambda: _parse_admin_ids(os.getenv("ADMIN_IDS", "")))
    bot_api_base: str = field(
        default_factory=lambda: os.getenv("BOT_API_BASE", "https://api.telegram.org").strip().rstrip("/")
    )
    db_path: Path = field(
        default_factory=lambda: BASE_DIR / os.getenv("DB_PATH", "data/helpdesk.db")
    )
    rag_dir: Path = field(default_factory=lambda: BASE_DIR / os.getenv("RAG_DIR", "RAG"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper())
    max_question_length: int = field(
        default_factory=lambda: max(200, min(10000, int(os.getenv("MAX_QUESTION_LENGTH", "2000"))))
    )
    rate_limit_per_minute: int = field(
        default_factory=lambda: max(1, min(120, int(os.getenv("RATE_LIMIT_PER_MINUTE", "20"))))
    )


settings = Settings()
