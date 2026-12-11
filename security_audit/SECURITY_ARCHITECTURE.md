# SECURITY_ARCHITECTURE.md — Security Architecture Map

## 1. Technology Stack (Extracted from Actual Code)
| Layer | Technology | Notes |
|-------|-----------|-------|
| Language | Python 3.10+ (tested 3.12) | Local-only execution. |
| Bot Framework | aiogram 3.4+ | Telegram compatible API client. |
| Bot API | Telegram-compatible API (`TelegramAPIServer.from_base`) | Default: `https://api.telegram.org`; Telegram: `https://api.telegram.org`. |
| Persistence | SQLite via aiosqlite | Local file: `data/helpdesk.db`. |
| FSM | aiogram MemoryStorage | In-memory (state lost on restart). |
| Config | python-dotenv + dataclass Settings | `.env` file; no secrets in code. |
| Logging | Python logging → stdout + `app.log` | Configurable level. |
| Document Ingest | python-docx, openpyxl | FAQ seed from docx/xlsx. |
| Runtime | Windows + `start_bot.bat` (Python 3.12) | Local process; long-polling bot. |

## 2. Project File Map
```
university-bot/
├── app/
│   ├── main.py                # Entry point; bot init; router registration; start_polling
│   ├── config.py              # Settings dataclass; loads .env; parses ADMIN_IDS
│   ├── db/
│   │   └── database.py        # SQLite schema + parameterized queries
│   ├── handlers/
│   │   ├── main_menu_handler.py   # /start; menu navigation; callback dispatch
│   │   ├── faq_handler.py         # FAQ browse/search via JSON (RAG/faq_structured.json)
│   │   ├── question_handler.py    # Question submission flow (FSM) → db.create_question
│   │   ├── admin_handler.py       # /admin gated by is_admin()
│   │   ├── staff_handler.py       # Includes RAG/staff_salary router
│   │   └── faculty_handler.py     # Includes RAG/faculty_salary router
│   ├── services/
│   │   └── faq_service.py     # FAQ business logic + docx seeding
│   └── utils/
│       └── logger.py          # logger factory
├── RAG/
│   ├── staff_salary.py        # Salary calc engine + aiogram router
│   ├── faculty_salary.py      # Salary calc engine + aiogram router
│   ├── faq_structured.json    # Structured FAQ data (loaded at module import)
│   ├── *.docx / *.xlsx        # Source documents
│   └── *.rar                  # Project archive copies
├── seed_faq.py                # CLI to seed FAQ into DB from docx
├── start_bot.bat              # Windows launcher
├── requirements.txt           # 5 deps
└── .env.example
```

## 3. Entry Points (Data In)
1. **Telegram Messages** — user text via long-poll `dp.start_polling`. All untrusted.
   - Routes: main_menu_handler (F.text.in_(MAIN_CATEGORIES)), question_handler (FSM), faq_handler (search FSM).
2. **Callback Queries** — inline button data via `router.callback_query`. Parsed with `callback.data.split(":")`.
3. **Commands** — `/start`, `/admin`, `/staff_salary`, `/faculty_salary` (Command filter).
4. **File Ingest (admin/ops)** — `seed_faq.py` reads docx/xlsx from `settings.rag_dir`; `FAQService.seed_from_docx` reads `docx_path`.
5. **Config (env)** — `.env` → Settings dataclass (`BOT_TOKEN`, `ADMIN_IDS`, `BOT_API_BASE`, `DB_PATH`, `LOG_LEVEL`, etc.).

## 4. Trust Boundaries
- **TB-1: User ↔ Bot** — untrusted input crosses into aiogram handlers. No authentication of end users; only `ADMIN_IDS` gates /admin.
- **TB-2: Bot ↔ Bot API** — token authenticates; base URL configurable (must be trusted endpoint, TLS).
- **TB-3: Bot ↔ SQLite** — local file; file-system access = data access. Queries parameterized.
- **TB-4: Ops ↔ File Ingest** — docx/xlsx seeding runs as a separate script with write access to DB.
- **TB-5: Dev ↔ Env** — `.env` secrets; must not be committed or logged.

## 5. Sensitive Assets
| Asset | Location | Sensitivity |
|-------|----------|-------------|
| Bot API token | `.env` (BOT_TOKEN) | Critical (full bot control) |
| Admin user IDs | `.env` (ADMIN_IDS) | High (admin panel access) |
| User questions (body text) | SQLite `questions.body` | Medium-High (may contain PII) |
| User identifiers | SQLite `users`, `questions` | Medium (platform IDs) |
| Salary tables/formulas | `RAG/*_salary.py`, `.xlsx` | Medium (institutional data) |
| FAQ content | `RAG/faq_structured.json` + SQLite | Low-Medium |
| App logs | `app.log` | Medium (may echo user data) |

## 6. Communication / Data Flow
```
User(Telegram) ──msg/callback──> aiogram handlers ──> (FSM state)
                                   │
                                   ├── question flow ──> Database.create_question (SQLite)
                                   ├── FAQ flow ──> in-memory FAQ maps (from JSON at import)
                                   ├── salary flows ──> RAG routers ──> in-memory calc
                                   └── /admin ──> is_admin(user.id in ADMIN_IDS)
User(Telegram) <──reply/keyboard── aiogram handlers
Bot <──poll updates── Bot API (api.telegram.org or api.telegram.org)  [TLS]
Ops/CLI ──seed_faq.py──> FAQService.seed_from_docx(docx/xlsx) ──> Database (SQLite)
```

## 7. Notable Security-Relevant Code Locations
- `config.py:25` — BOT_TOKEN read from env (no hardcoded value observed).
- `admin_handler.py:15-16` — `is_admin()` = membership in `settings.admin_ids`.
- `main.py:54` — `session = AiohttpSession(api=TelegramAPIServer.from_base(settings.bot_api_base))` — base configurable.
- `main.py:77-81` — `dp.start_polling(..., drop_pending_updates=True)` — polling mode (no webhook).
- `database.py` — all queries use `?` parameter placeholders (verified on read).
- `question_handler.py:60-61` — `create_question(tracking_id, str(user.id), domain, message.text)` — body not length-checked in handler (config has MAX_QUESTION_LENGTH but enforcement not observed).
- `faq_handler.py:18` — JSON path built from `Path(__file__)` (not user-controlled) → low path-traversal risk.

## 8. Open Questions (to resolve in later phases)
- Is `MAX_QUESTION_LENGTH` actually enforced anywhere? (Observed in config, not in handlers.)
- Is `RATE_LIMIT_PER_MINUTE` actually enforced? (Observed in config, no middleware seen.)
- Are any secrets embedded in the RAR archives in `RAG/`?
- Does `app.log` contain user message content or tokens?
- What is the deployment/production boundary vs. this local dev layout?
