"""Main menu handler for the University Smart Helpdesk bot.
Handles the /start command and main menu navigation."""
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

from app.config import settings
from app.db.database import Database
import logging

logger = logging.getLogger("helpdesk-bot")

router = Router(name="main_menu")

# Main menu categories (simplified)
MAIN_CATEGORIES = [
    "محاسبه حقوق بازنشستگی",
    "سؤالات متداول",
    "ارتباط با ما",
    "درباره ربات"
]

# Category to domain mapping
CATEGORY_TO_DOMAIN = {
    "محاسبه حقوق بازنشستگی": "salary",
    "سؤالات متداول": "faq",
    "ارتباط با ما": "contact",
    "درباره ربات": "about"
}

async def start_handler(message: Message, db: Database) -> None:
    """Handle /start command and show main menu."""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=cat, callback_data=f"main_menu:{cat}")]
        for cat in MAIN_CATEGORIES
    ])
    
    await message.answer(
        "🎓 ربات هوشمند میز خدمت امور اداری دانشگاه\n\n"
        "برای شروع، یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=keyboard
    )

async def show_submenu(message: Message, category: str, db: Database) -> None:
    """Show submenu for a selected main category."""
    
    if category == "سؤالات متداول":
        from app.handlers import faq_handler
        await faq_handler.faq_command_handler(message, db)
        return
        
    elif category == "محاسبه حقوق بازنشستگی":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="هیات علمی", callback_data="facsal:start:")],
            [InlineKeyboardButton(text="کارمند", callback_data="stfsal:start:")],
            [InlineKeyboardButton(text="بازگشت به منوی اصلی", callback_data="main_menu_back")],
        ])
        await message.answer(
            "💰 محاسبه حقوق و مزایا (بازنشستگی)\n\n"
            "لطفاً گروه خود را انتخاب کنید:",
            reply_markup=keyboard
        )
        return
        
    elif category == "ارتباط با ما":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="بازگشت به منوی اصلی", callback_data="main_menu_back")],
        ])
        await message.answer(
            "📞 ارتباط با ما\n\n"
            "این بخش فعلاً در حال چای‌دم‌کردن توسط توسعه‌دهندگان است! ☕️\n"
            "به محض آماده شدن، خبرتان می‌کنیم. فعلاً می‌توانید از بخش «سؤالات متداول» استفاده کنید.",
            reply_markup=keyboard
        )
        return
        
    elif category == "درباره ربات":
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="بازگشت به منوی اصلی", callback_data="main_menu_back")],
        ])
        await message.answer(
            "ℹ️ درباره ربات\n\n"
            "این ربات هوشمند برای کمک به امور اداری دانشگاه University طراحی شده است.\n\n"
            "امکانات فعلی:\n"
            "• محاسبه حقوق و مزایا (هیات علمی و کارمندان)\n"
            "• پاسخ به سؤالات متداول بر اساس آیین‌نامه‌ها\n\n"
            "در صورت مشاهده هرگونه مغایرت در محاسبات، با امور اداری تماس بگیرید.",
            reply_markup=keyboard
        )
        return
    
    # Default fallback
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="بازگشت به منوی اصلی", callback_data="main_menu_back")],
    ])
    await message.answer(f"بخش «{category}» در حال حاضر در دسترس نیست.", reply_markup=keyboard)

async def main_menu_text_handler(message: Message, db: Database) -> None:
    """Handle main menu category selection via text message."""
    category = message.text or ""
    if category not in MAIN_CATEGORIES:
        return  # Ignore other texts, let other handlers deal with them
    await show_submenu(message, category, db)

async def callback_handler(callback: CallbackQuery, db: Database) -> None:
    """Handle callback queries from inline buttons."""
    callback_data = callback.data or ""
    
    try:
        if callback_data == "main_menu_back":
            await start_handler(callback.message, db)
            await callback.answer()
            return
        if callback_data.startswith("main_menu:"):
            main_category = callback_data.split(":", 1)[1]
            if main_category in MAIN_CATEGORIES:
                await show_submenu(callback.message, main_category, db)
            else:
                await callback.message.answer("این بخش در حال حاضر در دسترس نیست.")
        await callback.answer()
    except Exception as exc:
        logger.warning("callback_handler error for %s: %s", callback_data, exc)
        try:
            await callback.answer("خطا در پردازش درخواست.", show_alert=False)
        except Exception as exc:
            logger.warning("Failed to send error callback answer for %s: %s", callback_data, exc)

# Register handlers
router.message.register(start_handler, Command("start"))
router.message.register(main_menu_text_handler, F.text.in_(MAIN_CATEGORIES))
router.callback_query.register(callback_handler, F.data.startswith("main_menu:") | (F.data == "main_menu_back"))
