"""Question handler - Submit and track user questions."""
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from app.db.database import Database
import logging
import uuid

logger = logging.getLogger("helpdesk-bot")

router = Router(name="question")

# Single source of truth for valid question domains.
# SEC-08: callback data is attacker-controllable; only these values are accepted.
QUESTION_DOMAINS: dict[str, str] = {
    "non-faculty": "کارگزینی غیرهیات علمی",
    "faculty": "کارگزینی هیئت علمی",
    "retirement": "امور بازنشستگی",
    "welfare": "امور رفاه",
    "attendance": "حضور و غیاب",
}


class QuestionStates(StatesGroup):
    choosing_domain = State()
    entering_body = State()


async def question_start_handler(message: Message, state: FSMContext) -> None:
    """Start question submission flow."""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=name, callback_data=f"qdomain:{code}")]
        for code, name in QUESTION_DOMAINS.items()
    ])
    await state.set_state(QuestionStates.choosing_domain)
    await message.answer("📝 لطفاً domain سوال خود را انتخاب کنید:", reply_markup=keyboard)


async def question_domain_callback(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    """Handle domain selection for question."""
    parts = callback.data.split(":")
    if len(parts) != 2:
        await callback.answer()
        return
    domain = parts[1]
    # SEC-08: reject any value not in the server-side allowlist.
    if domain not in QUESTION_DOMAINS:
        logger.warning("Rejected qdomain callback with unknown domain: %r", domain)
        await callback.answer("❌ domain نامعتبر است.", show_alert=True)
        return
    await state.update_data(domain=domain)
    await state.set_state(QuestionStates.entering_body)
    await callback.message.answer("✍️ لطفاً سوال خود را بنویسید:")
    await callback.answer()


async def question_body_handler(message: Message, state: FSMContext, db: Database) -> None:
    """Handle question body submission."""
    data = await state.get_data()
    domain = data.get("domain")
    if not domain:
        await message.answer("❌ خطا در ذخیره domains. لطفاً دوباره شروع کنید.")
        await state.clear()
        return
    
    tracking_id = str(uuid.uuid4())[:8].upper()
    question_id = await db.create_question(tracking_id, str(message.from_user.id), domain, message.text)
    
    await state.clear()
    await message.answer(
        f"✅ سوال شما ثبت شد.\n\n"
        f"🔢 کد پیگیری: <code>{tracking_id}</code>\n"
        f"📂 domains: {domain}\n"
        f"📅 تاریخ ثبت: {message.date}\n\n"
        f"کارشناسان بررسی می‌کنند و به شما پاسخ می‌دهند."
    )


# Register handlers
router.message.register(question_start_handler, F.text == "ثبت سؤال جدید")
router.callback_query.register(question_domain_callback, F.data.startswith("qdomain:"))
router.message.register(question_body_handler, QuestionStates.entering_body, F.text)