"""Admin handler - Basic admin commands."""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command

from app.config import settings
from app.db.database import Database
import logging

logger = logging.getLogger("helpdesk-bot")

router = Router(name="admin")


def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids


async def admin_command_handler(message: Message) -> None:
    """Handle /admin command."""
    user_id = message.from_user.id
    if not is_admin(user_id):
        await message.answer("❌ شما به این بخش دسترسی ندارید.")
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="مدیریت سوالات", callback_data="admin:questions")],
        [InlineKeyboardButton(text="مدیریت FAQ", callback_data="admin:faq")],
        [InlineKeyboardButton(text="کاربران", callback_data="admin:users")],
    ])
    await message.answer("🔧 پنل مدیریت - لطفاً گزینه را انتخاب کنید:", reply_markup=keyboard)


# Register handlers
router.message.register(admin_command_handler, Command("admin"))