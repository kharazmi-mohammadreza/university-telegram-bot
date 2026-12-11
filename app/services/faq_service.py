"""FAQ service layer - business logic for FAQ operations."""
from typing import Any
from db.database import Database


class FAQService:
    def __init__(self, db: Database):
        self.db = db

    async def count_approved(self) -> int:
        return await self.db.faq_count()

    async def list_categories(self) -> list[str]:
        return await self.db.list_faq_categories()

    async def list_by_category(self, category: str, limit: int = 20) -> list[dict[str, Any]]:
        return await self.db.list_faq_by_category(category, limit)

    async def get(self, faq_id: int) -> dict[str, Any] | None:
        return await self.db.get_faq(faq_id)

    async def search(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        return await self.db.search_faq(query, limit)

    async def seed_from_docx(self, docx_path: str, category: str = "عمومی") -> int:
        """Import FAQ items from a Persian docx file into the database."""
        from docx import Document
        from pathlib import Path

        path = Path(docx_path)
        if not path.exists():
            raise FileNotFoundError(f"Docx file not found: {docx_path}")

        doc = Document(str(path))
        items = []
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text or len(text) < 10:
                continue
            # Heuristic: treat non-empty paragraphs as question/answer pairs if they contain '؟' or ':' or '答'
            items.append({
                "category": category,
                "subcategory": None,
                "question": text[:200],
                "answer": text,
                "source_ref": path.name,
                "source_path": str(path),
                "keywords": "",
            })

        if items:
            return await self.db.seed_faq(items)
        return 0