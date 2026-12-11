"""FAQ handler - Browse, search, and view FAQ items (structured from regulation guide)."""
import json
import os
from pathlib import Path
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from app.db.database import Database
import logging

logger = logging.getLogger("helpdesk-bot")

router = Router(name="faq")

# Load structured FAQ data
def _load_faq_data():
    """Load structured FAQ from JSON file."""
    json_path = Path(__file__).parent.parent.parent / "RAG" / "faq_structured.json"
    if json_path.exists():
        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"sections": []}

FAQ_DATA = _load_faq_data()

# Map for section navigation
SECTION_MAP = {}
SUBSECTION_MAP = {}
QUESTION_MAP = {}

def _build_maps():
    """Build lookup maps for sections and questions."""
    global SECTION_MAP, SUBSECTION_MAP, QUESTION_MAP
    SECTION_MAP = {}
    SUBSECTION_MAP = {}
    QUESTION_MAP = {}
    
    qid = 1
    for si, section in enumerate(FAQ_DATA.get("sections", [])):
        if not section.get("subsection"):
            continue
        section_key = f"s{si}"
        SECTION_MAP[section_key] = {
            "title": section["title"],
            "index": si,
            "subsections": []
        }
        for subi, subsection in enumerate(section["subsection"]):
            sub_key = f"s{si}_sub{subi}"
            SUBSECTION_MAP[sub_key] = {
                "title": subsection["title"],
                "section_key": section_key,
                "questions": []
            }
            SECTION_MAP[section_key]["subsections"].append(sub_key)
            for qi, q in enumerate(subsection.get("questions", [])):
                q_key = f"q{qid}"
                QUESTION_MAP[q_key] = {
                    "section": section["title"],
                    "subsection": subsection["title"],
                    "number": q["number"],
                    "question": q["question"],
                    "answer": q["answer"],
                    "source": q.get("source", ""),
                    "sub_key": sub_key,
                    "section_key": section_key
                }
                SUBSECTION_MAP[sub_key]["questions"].append(q_key)
                qid += 1

_build_maps()


class FAQSearchState(StatesGroup):
    waiting_for_query = State()


def _get_main_sections_keyboard():
    """Build keyboard for main FAQ sections."""
    rows = []
    for section_key, section_info in SECTION_MAP.items():
        title = section_info["title"]
        # Shorten long titles for button
        if len(title) > 40:
            title = title[:37] + "..."
        rows.append([InlineKeyboardButton(text=title, callback_data=f"faq:sec:{section_key}")])
    
    rows.append([
        InlineKeyboardButton(text="🔍 جستجو در سوالات", callback_data="faq:search"),
        InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _get_subsections_keyboard(section_key: str):
    """Build keyboard for subsections of a section."""
    section_info = SECTION_MAP.get(section_key)
    if not section_info:
        return _get_main_sections_keyboard()
    
    rows = []
    for sub_key in section_info["subsections"]:
        sub_info = SUBSECTION_MAP.get(sub_key)
        if sub_info:
            title = sub_info["title"]
            if len(title) > 40:
                title = title[:37] + "..."
            rows.append([InlineKeyboardButton(text=title, callback_data=f"faq:sub:{sub_key}")])
    
    rows.append([
        InlineKeyboardButton(text="⬅️ بازگشت به دسته‌بندی‌ها", callback_data="faq:back_to_sections"),
        InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _get_questions_keyboard(sub_key: str, page: int = 0, per_page: int = 8):
    """Build keyboard for questions in a subsection."""
    sub_info = SUBSECTION_MAP.get(sub_key)
    if not sub_info:
        return _get_main_sections_keyboard()
    
    questions = sub_info["questions"]
    start = page * per_page
    end = start + per_page
    page_questions = questions[start:end]
    
    rows = []
    for q_key in page_questions:
        q_info = QUESTION_MAP.get(q_key)
        if q_info:
            q_text = f"{q_info['number']}. {q_info['question']}"
            if len(q_text) > 45:
                q_text = q_text[:42] + "..."
            rows.append([InlineKeyboardButton(text=q_text, callback_data=f"faq:q:{q_key}")])
    
    # Pagination
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text="◀️ قبلی", callback_data=f"faq:subpage:{sub_key}:{page-1}"))
    if end < len(questions):
        nav_buttons.append(InlineKeyboardButton(text="بعدی ▶️", callback_data=f"faq:subpage:{sub_key}:{page+1}"))
    if nav_buttons:
        rows.append(nav_buttons)
    
    rows.append([
        InlineKeyboardButton(text="⬅️ بازگشت به زیرمجموعه‌ها", callback_data=f"faq:back_to_sub:{sub_info['section_key']}"),
        InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")
    ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _get_answer_keyboard(q_key: str):
    """Build keyboard for answer view."""
    q_info = QUESTION_MAP.get(q_key)
    sub_key = q_info.get("sub_key", "") if q_info else ""
    section_key = q_info.get("section_key", "") if q_info else ""
    
    rows = [
        [InlineKeyboardButton(text="⬅️ بازگشت به لیست سوالات", callback_data=f"faq:sub:{sub_key}")],
        [InlineKeyboardButton(text="⬅️ بازگشت به زیرمجموعه‌ها", callback_data=f"faq:back_to_sub:{section_key}")],
        [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def faq_command_handler(message: Message, db: Database = None) -> None:
    """Show FAQ main sections."""
    if not SECTION_MAP:
        await message.answer(
            "❌ داده‌های سوالات پرتکرار در دسترس نیست.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")]
            ])
        )
        return
    
    keyboard = _get_main_sections_keyboard()
    await message.answer(
        "📚 <b>سوالات پرتکرار (FAQ)</b>\n\n"
        "لطفاً یکی از بخش‌های زیر را انتخاب کنید:\n\n"
        "🔹 برای جستجو در سوالات از دکمه «جستجو» استفاده کنید.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


async def faq_section_handler(callback: CallbackQuery, db: Database = None) -> None:
    """Handle section selection."""
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer()
        return
    
    section_key = parts[2]
    section_info = SECTION_MAP.get(section_key)
    if not section_info:
        await callback.answer("بخش یافت نشد.")
        return
    
    keyboard = _get_subsections_keyboard(section_key)
    await callback.message.edit_text(
        f"📂 <b>{section_info['title']}</b>\n\n"
        "لطفاً زیرمجموعه مورد نظر را انتخاب کنید:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_subsection_handler(callback: CallbackQuery, db: Database = None) -> None:
    """Handle subsection selection - show questions."""
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer()
        return
    
    sub_key = parts[2]
    sub_info = SUBSECTION_MAP.get(sub_key)
    if not sub_info:
        await callback.answer("زیرمجموعه یافت نشد.")
        return
    
    keyboard = _get_questions_keyboard(sub_key)
    await callback.message.edit_text(
        f"📌 <b>{sub_info['title']}</b>\n\n"
        "لطفاً سوال مورد نظر را انتخاب کنید:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_subpage_handler(callback: CallbackQuery, db: Database = None) -> None:
    """Handle pagination for questions."""
    parts = callback.data.split(":")
    if len(parts) < 4:
        await callback.answer()
        return
    
    sub_key = parts[2]
    try:
        page = int(parts[3])
    except ValueError:
        page = 0
    
    sub_info = SUBSECTION_MAP.get(sub_key)
    if not sub_info:
        await callback.answer("زیرمجموعه یافت نشد.")
        return
    
    keyboard = _get_questions_keyboard(sub_key, page=page)
    await callback.message.edit_text(
        f"📌 <b>{sub_info['title']}</b>\n\n"
        "لطفاً سوال مورد نظر را انتخاب کنید:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_question_handler(callback: CallbackQuery, db: Database = None) -> None:
    """Show answer for a specific question."""
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer()
        return
    
    q_key = parts[2]
    q_info = QUESTION_MAP.get(q_key)
    if not q_info:
        await callback.answer("سوال یافت نشد.")
        return
    
    # Format answer text
    answer_text = (
        f"❓ <b>{q_info['number']}. {q_info['question']}</b>\n\n"
        f"📝 <b>پاسخ:</b>\n{q_info['answer']}\n"
    )
    if q_info.get('source'):
        answer_text += f"\n📎 <i>{q_info['source']}</i>"
    
    # Telegram message limit is ~4096 chars
    if len(answer_text) > 4000:
        answer_text = answer_text[:3997] + "..."
    
    keyboard = _get_answer_keyboard(q_key)
    await callback.message.edit_text(
        answer_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_back_to_sections_handler(callback: CallbackQuery, db: Database = None) -> None:
    """Go back to main sections list."""
    keyboard = _get_main_sections_keyboard()
    await callback.message.edit_text(
        "📚 <b>سوالات پرتکرار (FAQ)</b>\n\n"
        "لطفاً یکی از بخش‌های زیر را انتخاب کنید:\n\n"
        "🔹 برای جستجو در سوالات از دکمه «جستجو» استفاده کنید.",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_back_to_sub_handler(callback: CallbackQuery, db: Database = None) -> None:
    """Go back to subsections of a section."""
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer()
        return
    
    section_key = parts[2]
    section_info = SECTION_MAP.get(section_key)
    if not section_info:
        await callback.answer("بخش یافت نشد.")
        return
    
    keyboard = _get_subsections_keyboard(section_key)
    await callback.message.edit_text(
        f"📂 <b>{section_info['title']}</b>\n\n"
        "لطفاً زیرمجموعه مورد نظر را انتخاب کنید:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_search_start_handler(callback: CallbackQuery, state: FSMContext, db: Database = None) -> None:
    """Start FAQ search flow."""
    await state.set_state(FAQSearchState.waiting_for_query)
    await callback.message.edit_text(
        "🔍 <b>جستجو در سوالات پرتکرار</b>\n\n"
        "لطفاً عبارت مورد نظر خود را وارد کنید (حداقل ۲ کاراکتر):\n\n"
        "برای لغو، عبارت «لغو» را ارسال کنید.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")]
        ]),
        parse_mode="HTML"
    )
    await callback.answer()


async def faq_search_query_handler(message: Message, state: FSMContext, db: Database = None) -> None:
    """Handle search query."""
    query = (message.text or "").strip()
    
    if query in ("لغو", "cancel", "/cancel"):
        await state.clear()
        keyboard = _get_main_sections_keyboard()
        await message.answer(
            "📚 <b>سوالات پرتکرار (FAQ)</b>\n\n"
            "لطفاً یکی از بخش‌های زیر را انتخاب کنید:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        return
    
    if len(query) < 2:
        await message.answer("❌ عبارت جستجو باید حداقل ۲ کاراکتر باشد. لطفاً دوباره وارد کنید:")
        return
    
    # Search through all questions
    results = []
    query_lower = query.lower()
    for q_key, q_info in QUESTION_MAP.items():
        searchable = f"{q_info['question']} {q_info['answer']} {q_info['section']} {q_info['subsection']}".lower()
        if query_lower in searchable:
            results.append((q_key, q_info))
    
    await state.clear()
    
    if not results:
        await message.answer(
            f"🔍 نتیجه‌ای برای «{query}» یافت نشد.\n\n"
            "لطفاً عبارت دیگری را امتحان کنید یا از دسته‌بندی‌ها استفاده کنید.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔍 جستجوی مجدد", callback_data="faq:search")],
                [InlineKeyboardButton(text="⬅️ بازگشت به دسته‌بندی‌ها", callback_data="faq:back_to_sections")],
                [InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")]
            ])
        )
        return
    
    # Show results (limit to 10)
    rows = []
    for q_key, q_info in results[:10]:
        q_text = f"{q_info['number']}. {q_info['question']}"
        if len(q_text) > 45:
            q_text = q_text[:42] + "..."
        rows.append([InlineKeyboardButton(text=q_text, callback_data=f"faq:q:{q_key}")])
    
    rows.append([InlineKeyboardButton(text="🔍 جستجوی مجدد", callback_data="faq:search")])
    rows.append([InlineKeyboardButton(text="⬅️ بازگشت به دسته‌بندی‌ها", callback_data="faq:back_to_sections")])
    rows.append([InlineKeyboardButton(text="🏠 بازگشت به منوی اصلی", callback_data="main_menu_back")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=rows)
    await message.answer(
        f"🔍 <b>نتایج جستجو برای «{query}»</b>\n\n"
        f"تعداد نتایج: {len(results)} مورد" + (" (نمایش ۱۰ مورد اول)" if len(results) > 10 else "") + "\n\n"
        "لطفاً سوال مورد نظر را انتخاب کنید:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )


# Register handlers
router.callback_query.register(faq_section_handler, F.data.startswith("faq:sec:"))
router.callback_query.register(faq_subsection_handler, F.data.startswith("faq:sub:") & ~F.data.startswith("faq:subpage:"))
router.callback_query.register(faq_subpage_handler, F.data.startswith("faq:subpage:"))
router.callback_query.register(faq_question_handler, F.data.startswith("faq:q:"))
router.callback_query.register(faq_back_to_sections_handler, F.data == "faq:back_to_sections")
router.callback_query.register(faq_back_to_sub_handler, F.data.startswith("faq:back_to_sub:"))
router.callback_query.register(faq_search_start_handler, F.data == "faq:search")
router.message.register(faq_search_query_handler, FAQSearchState.waiting_for_query)
