"""Seed FAQ items from RAG documents into SQLite database."""
import asyncio
from pathlib import Path

from app.config import settings
from app.db.database import Database
from app.services.faq_service import FAQService

DOCX_FILES = [
    settings.rag_dir / "راهنمای_مقررات_استخدامی_دانشگاه.docx",
    settings.rag_dir / "آئین نامه اعضای هیات علمی رای اجرا از تاریخ 14041101 متنی.docx",
    settings.rag_dir / "آیین‌نامه‌ی استخدامی اعضای غیر هیات علمی مصوب سال ۱۴۰۴۰۷۱۴  متنی.docx",
]


async def main():
    db = Database(settings.db_path)
    await db.init()
    service = FAQService(db)

    count_before = await service.count_approved()
    print(f"Approved FAQ items before seed: {count_before}")

    for docx_path in DOCX_FILES:
        if not docx_path.exists():
            print(f"SKIP (not found): {docx_path}")
            continue
        print(f"Seeding from: {docx_path}")
        inserted = await service.seed_from_docx(str(docx_path), category="راهنمایימושی")
        print(f"  Inserted: {inserted}")

    count_after = await service.count_approved()
    print(f"Approved FAQ items after seed: {count_after}")


if __name__ == "__main__":
    asyncio.run(main())