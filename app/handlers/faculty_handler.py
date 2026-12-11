"""Faculty handler - Integrates with existing faculty_salary.py."""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command

# Import existing faculty salary module from RAG
import sys
import os

RAG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "RAG")
if RAG_PATH not in sys.path:
    sys.path.insert(0, RAG_PATH)

try:
    from faculty_salary import router as faculty_router, start_flow as faculty_start_flow
except ImportError as e:
    faculty_router = None
    faculty_start_flow = None

from app.db.database import Database
import logging

logger = logging.getLogger("helpdesk-bot")

router = Router(name="faculty")


async def faculty_command_handler(message: Message) -> None:
    """Handle /faculty_salary command."""
    if faculty_start_flow:
        from aiogram.fsm.context import FSMContext
        # Note: state will be injected by dispatcher if registered properly
        pass
    await message.answer(
        "🎓 محاسبه حقوق اعضای هیات علمی\n\n"
        "برای استفاده از دستور /faculty_salary، لطفاً ربات را با توکن معتبر اجرا کنید."
    )


# Register handlers
router.message.register(faculty_command_handler, Command("faculty_salary"))

# If faculty router is available, include its routes
if faculty_router:
    router.include_router(faculty_router)