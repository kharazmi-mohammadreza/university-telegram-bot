"""Staff handler - Integrates with existing staff_salary.py."""
from aiogram import Router, F
from aiogram.types import Message
from aiogram.filters import Command

import sys
import os

RAG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "RAG")
if RAG_PATH not in sys.path:
    sys.path.insert(0, RAG_PATH)

try:
    from staff_salary import router as staff_router, start_flow as staff_start_flow
except ImportError as e:
    staff_router = None
    staff_start_flow = None

from app.db.database import Database
import logging

logger = logging.getLogger("helpdesk-bot")

router = Router(name="staff")


async def staff_command_handler(message: Message) -> None:
    """Handle /staff_salary command."""
    await message.answer(
        "👥 محاسبه حقوق اعضا غیرهیات علمی\n\n"
        "برای استفاده از دستور /staff_salary، لطفاً ربات را با توکن معتبر اجرا کنید."
    )


# Register handlers
router.message.register(staff_command_handler, Command("staff_salary"))

# If staff router is available, include its routes
if staff_router:
    router.include_router(staff_router)