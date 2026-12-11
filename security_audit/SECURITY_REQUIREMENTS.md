# SECURITY_REQUIREMENTS.md — Phase 1: Security Requirements Mapping

## Mission Phase: Phase 1
**Status:** In Progress  
**Date:** 2026-12-05 (Iran Standard Time, UTC+03:30)  
**Product:** University Smart Helpdesk Bot (Telegram Bot)  
**Environment:** Local-only, Windows, Python 3.10+, aiogram 3.x, SQLite (local file), long-polling

---

## 1. Formal Requirements Sources (Reviewed)

The mission directive lists these priority sources:

| Priority | Source | Access Status | Notes |
|----------|--------|---------------|-------|
| 1 | AFTA (مرکز مدیریت راهبردی افتا) — formal product security assessment requirements | **Not Available** | No formal AFTA document, lab checklist, or certificate criteria accessible. Limitation recorded. |
| 2 | IT Organization / accredited assessor formal requirements | **Not Available** | No formal assessor checklist accessible. |
| 3 | ISO/IEC 27001, ISO/IEC 27002, ISO/IEC 15408 | Partially known | Public domain; no certified auditor mapping. |
| 4 | OWASP ASVS (Application Security Verification Standard) | Public domain | Applied as best-effort mapping. |
| 5 | OWASP Top 10 (2021) | Public domain | Applied as best-effort mapping. |
| 6 | OWASP API Security Top 10 (2023) | Public domain | Applied where API/Bot integration is relevant. |
| 7 | CWE / CVE | Public domain | Used for dependency and code weakness identification. |
| 8 | Language/framework security docs (Python, aiogram) | Public domain | Applied for config and code-level guidance. |

**Explicit Limitation Recorded:** Access to formal AFTA assessment criteria and accredited lab checklist was **not available**. Requirements from sources 1 and 2 are therefore treated as **unknown / not determinable** and will be marked as such rather than assumed.

---

## 2. Product Scope for Applicability Determination

Before mapping requirements, the product boundaries were confirmed from actual code (Phase 0):

| Boundary Element | Detail |
|------------------|--------|
| Runtime | Local Windows process (`python -m app.main` or `start_bot.bat`), not a cloud/VPS service. |
| Network | Long-polling to Bot API (`api.telegram.org` or `api.telegram.org`) over HTTPS. No webhook server exposed. |
| Users | End users are Telegram platform users; no separate authentication system. |
| Admins | Gated solely by `ADMIN_IDS` environment variable. |
| Data Store | Local SQLite file (`data/helpdesk.db` by default). No remote database. |
| FSM | aiogram `MemoryStorage` (in-memory). Lost on restart. |
| Config | `.env` via python-dotenv; no secrets in source. |
| File ingest | `seed_faq.py` CLI reads `.docx`/`.xlsx` from `RAG/` into DB. |
| Salary calc | Read-only logic in `RAG/staff_salary.py`, `RAG/faculty_salary.py`; no external financial API. |

---

## 3. Applicability Matrix

Legend: **Applies** = requirement relevant to this product; **Not Applicable** = no attack surface / feature absent; **Partial** = relevant but needs custom adaptation; **Unknown** = formal requirement not available to assess.

### A. Authentication & Authorization

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| A-1 | User authentication | Partial | Users identified by platform user ID only (no password/OTP). By design for public helpdesk; least-privilege still applies to admin boundary. |
| A-2 | Admin access control | Applies | `/admin` gated by `is_admin()` against `settings.admin_ids` (env var). |
| A-3 | Role-based access | Partial | DB `users.role` column exists (`default 'user'`), but no code enforces roles beyond admin check. |
| A-4 | Session management | Partial | FSM via MemoryStorage; no session timeout/rotation observed. |
| A-5 | IDOR / Broken Access Control | Applies | User questions tracked by `tracking_id`; `get_question_by_tracking` allows optional `platform_user_id` filter — must verify enforcement. |
| A-6 | CSRF / request forgery | Partial | Bot API callbacks come from platform; no anti-CSRF token pattern needed for polling bot, but callback authenticity must be validated. |

### B. API Security

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| B-1 | Request validation | Applies | Incoming Updates/callbacks parsed by aiogram; must validate structure before use. |
| B-2 | API authorization (bot token) | Applies | `BOT_TOKEN` authenticates to Telegram API; must not leak. |
| B-3 | Token management | Applies | Token loaded from env; must not be logged or stored in DB. |
| B-4 | Replay attack prevention | Partial | Polling with `drop_pending_updates=True` reduces stale update risk; no nonce/idempotency for user actions. |
| B-5 | Rate limiting | Applies | `RATE_LIMIT_PER_MINUTE` config exists but **no enforcement middleware observed** in code. |
| B-6 | Endpoint abuse prevention | Partial | Commands and callback queries are the "endpoints"; no per-user throttling observed. |
| B-7 | API error handling | Applies | Handler exceptions caught generically; must avoid leaking DB/internal details to users. |
| B-8 | Response validation | Not Applicable | Bot consumes platform API; does not parse third-party JSON responses beyond aiogram's client. |

### C. Input Validation

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| C-1 | SQL Injection | Applies | All DB queries in `database.py` use `?` placeholders (parameterized). Strong baseline; must confirm with Bandit/Semgrep. |
| C-2 | Command Injection | Not Applicable | No `os.system`/`subprocess` with user input observed in handlers. |
| C-3 | Path Traversal | Partial | `seed_faq.py` reads docx paths from config (not user input). FAQ JSON path built from `__file__` (safe). |
| C-4 | XSS in displayed content | Partial | Bot messages use `parse_mode="HTML"`; FAQ answers and user-submitted question bodies could contain HTML if rendered unsanitized. |
| C-5 | File input validation | Partial | `seed_from_docx` reads arbitrary docx files; file size/type not restricted. Not a runtime attack surface unless admin runs seed. |
| C-6 | Encoding / Sanitization | Partial | No explicit sanitization of user text before DB insert or display. |
| C-7 | Length limits | Partial | `MAX_QUESTION_LENGTH=2000` in config but **no enforcement observed** in `question_handler.py`. |

### D. Data Protection & Privacy

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| D-1 | PII protection | Applies | User IDs, names, question bodies stored in SQLite. |
| D-2 | Encryption of sensitive data at rest | Partial | SQLite file not encrypted (no SQLCipher/TDE observed). |
| D-3 | Token/API key protection | Applies | `BOT_TOKEN` must not be logged/committed. |
| D-4 | Data retention / lifecycle | Not Implemented | No delete/retention policy for questions/feedback observed. |
| D-5 | Information disclosure | Applies | Error messages and logs must not expose user data or internals. |
| D-6 | Cross-user data isolation | Applies | Users must not see each other's questions; `platform_user_id` filtering must be enforced. |

### E. Cryptography

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| E-1 | Secure algorithms | Applies | TLS to Bot API (aiogram default); verify no custom crypto. |
| E-2 | Key management | Partial | No encryption keys beyond bot token; token is env-based. |
| E-3 | Secure random | Partial | `uuid.uuid4()` used for tracking IDs — acceptable for non-cryptographic IDs. |
| E-4 | Password hashing | Not Applicable | No user passwords stored (platform-authenticated users only). |
| E-5 | TLS / secure transport | Applies | Bot API calls over HTTPS; aiogram `AiohttpSession` default. |
| E-6 | Deprecated algorithms | Not Applicable | No custom cryptographic algorithms observed. |

### F. Configuration & Secrets

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| F-1 | Config file review | Applies | `.env.example` present; `.env` must not be committed. |
| F-2 | Environment variables | Applies | `BOT_TOKEN`, `ADMIN_IDS`, `BOT_API_BASE`, `DB_PATH`, etc. |
| F-3 | Hardcoded secrets | Applies | Scan must confirm no tokens in source/RAR archives. |
| F-4 | Git history | Partial | `.git` exists; must confirm no secrets committed historically. |
| F-5 | Debug settings | Partial | `LOG_LEVEL` configurable; DEBUG could log sensitive data. |
| F-6 | File permissions | Applies | Local SQLite file and `.env` must have restricted OS permissions. |
| F-7 | Production settings | Partial | No explicit production vs dev separation in code. |

### G. Dependency Security

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| G-1 | Vulnerable libraries | Applies | `requirements.txt` (aiogram, aiosqlite, python-dotenv, python-docx, openpyxl) must be audited via pip-audit/safety. |
| G-2 | Pinned versions | Partial | Versions use `>=` (not exact pins) → supply-chain drift risk. |
| G-3 | Known CVEs | Applies | Check CVE database for each dependency. |
| G-4 | Unused dependencies | Partial | All 5 deps appear used, but verify. |
| G-5 | Supply chain | Partial | RAR archives in `RAG/` may contain code copies; must exclude from distribution. |
| G-6 | Lock file | Not Applicable | No `poetry.lock`/`requirements.lock` observed. |

### H. Logging & Monitoring

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| H-1 | Security event logging | Partial | `app.log` exists; must confirm security events (admin access, failures) are logged. |
| H-2 | No secrets in logs | Applies | Must ensure `BOT_TOKEN` and user message bodies are not logged. |
| H-3 | Log injection | Partial | User input could reach logs via logger calls; must sanitize. |
| H-4 | Error handling | Applies | Exceptions caught; must not expose traces to end users. |
| H-5 | Suspicious activity traceability | Not Implemented | No audit trail for admin actions or failed access attempts. |

### I. Business Logic Security

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| I-1 | Bot command logic | Applies | `/staff_salary`, `/faculty_salary`, `/admin`, `/start`, question submission. |
| I-2 | Bypass prevention | Applies | Admin gate, domain selection FSM, callback parsing must not be bypassable. |
| I-3 | Callback abuse | Applies | Callback data parsed via `split(":")`; must validate structure before use. |
| I-4 | Cross-user info access | Applies | Questions/FAQ must not leak between users. |
| I-5 | Duplicate request prevention | Not Implemented | No idempotency key for question submission. |
| I-6 | Salary calculation integrity | Partial | Formulas in `RAG/*_salary.py` are informational; disclaimers present. Must not present as official. |

### J. Availability & Abuse Protection

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| J-1 | Rate limiting | Applies | Config exists; enforcement missing (see B-5). |
| J-2 | Bulk request protection | Not Implemented | No throttling on message/question submission. |
| J-3 | Resource limits | Partial | `max_question_length` config exists but not enforced. |
| J-4 | CPU/RAM abuse | Not Applicable | Local process; no multi-tenant resource isolation needed. |
| J-5 | Message/file size limits | Partial | Telegram platform imposes some limits; app-level not observed. |
| J-6 | Processing loops | Not Applicable | No recursive user-driven processing observed. |
| J-7 | Timeout / retry | Partial | aiogram polling has built-in timeouts; no custom retry backoff observed. |

### K. Secure Software Development

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| K-1 | Code quality | Applies | Review for security anti-patterns. |
| K-2 | Exception management | Applies | Handlers catch exceptions; must avoid information leakage. |
| K-3 | Layer separation | Partial | Handlers call DB directly; service layer exists for FAQ only. |
| K-4 | Security testing | Partial | No security tests in repo; to be added in mission. |
| K-5 | Least Privilege | Partial | Admin check exists; no other privilege boundaries. |
| K-6 | Defense in Depth | Partial | Parameterized queries + env config are good; missing rate limit, encryption, log sanitization. |

### L. Deployment & Infrastructure

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| L-1 | Execution environment security | Applies | Local Windows host; file permissions on `.env`, SQLite, logs. |
| L-2 | Server config | Not Applicable | No web server; polling client only. |
| L-3 | OS access controls | Applies | Local user must protect `.env` and DB file. |
| L-4 | File/folder permissions | Applies | `data/helpdesk.db`, `.env`, `app.log` need restricted access. |
| L-5 | Network security | Partial | Outbound HTTPS to Bot API only; no inbound ports. |
| L-6 | Backup management | Not Implemented | No DB backup/restore procedure observed. |
| L-7 | Admin access management | Applies | `ADMIN_IDS` env var; must be protected. |
| L-8 | Dev vs Prod separation | Not Implemented | Single settings object; no environment profiles. |

### M. Telegram-Specific Security

| Ref | Requirement | Applies? | Justification / Mapping |
|-----|-------------|----------|-------------------------|
| M-1 | Telegram request validation | Applies | Updates must come from Telegram API (`api.telegram.org`); base URL configurable. |
| M-2 | Update structure validation | Applies | aiogram parses Updates; malformed callbacks/messages must not crash handlers. |
| M-3 | Sender authenticity | Partial | Platform user ID trusted as provided by Telegram; no end-to-end verification of sender identity beyond platform. |
| M-4 | Callback Query validation | Applies | Callback data split by `:`; structure must be validated before indexing. |
| M-5 | Admin commands | Applies | `/admin` panel gated by `ADMIN_IDS`. |
| M-6 | Secure API connection | Applies | `BOT_API_BASE` must point to trusted Telegram endpoint; TLS enforced. |
| M-7 | Replay / duplicate prevention | Not Implemented | No update_id dedup beyond `drop_pending_updates`. |
| M-8 | API limit handling | Partial | No explicit handling of Telegram rate limits/flood control observed. |
| M-9 | Webhook security | Not Applicable | Polling mode used; no webhook server. |
| M-10 | Polling security | Applies | Long-polling with `drop_pending_updates=True` reduces stale-update risk. |

---

## 4. Non-Applicable Requirements (with justification)

| Ref | Requirement | Why Not Applicable |
|-----|-------------|-------------------|
| B-8 | Third-party API response validation | Bot does not consume external JSON APIs beyond Telegram client. |
| C-2 | Command Injection | No shell/subprocess execution with user input. |
| E-4 | Password hashing | No user passwords (platform-authenticated). |
| E-6 | Deprecated crypto algorithms | No custom cryptography implemented. |
| G-6 | Dependency lock file | No lock file tooling in project; add `requirements.lock` as improvement if desired. |
| J-4 | Multi-tenant CPU/RAM isolation | Single-instance local bot; not a shared hosting platform. |
| J-6 | Processing loop prevention | No recursive user-driven workloads. |
| L-2 | Web server hardening | No web server; polling client only. |
| M-9 | Webhook security | Polling mode only; no webhook endpoint exposed. |

---

## 5. Gaps / Unknowns (Recorded per Mission Rule #11)

| ID | Gap | Source Unavailable | Impact on Mission |
|----|-----|-------------------|-------------------|
| GAP-01 | Formal AFTA product security assessment criteria | AFTA / center not accessible | Cannot confirm certificate-readiness against AFTA; will document as "not determinable" rather than assume compliance. |
| GAP-02 | Accredited assessor checklist | Assessor not accessible | Same as GAP-01. |
| GAP-03 | Telegram-specific security documentation beyond aiogram compatibility | Telegram platform docs not accessible | M-section mapped based on observed code behavior; Telegram-specific rate limits/flood rules unknown. |

---

## 6. Traceability (Requirement → Implementation Location)

| Requirement | Implemented In | Status |
|-------------|---------------|--------|
| Parameterized SQL queries | `app/db/database.py` | Present (verified by code read) |
| Bot token from env | `app/config.py:25` | Present |
| Admin access control | `app/handlers/admin_handler.py:15-16` | Present (`is_admin`) |
| Role column in DB | `app/db/database.py:18` | Present (column exists, not enforced) |
| User question tracking | `app/db/database.py:185-196` | Present |
| Question length limit (config only) | `app/config.py:35-37` | Config present; **not enforced in handler** |
| Rate limit (config only) | `app/config.py:38-40` | Config present; **not enforced** |
| FSM storage | `app/main.py:61` | MemoryStorage (in-memory) |
| Polling with drop_pending | `app/main.py:77-81` | Present |
| FAQ JSON load | `app/handlers/faq_handler.py:18-24` | Present (safe path from `__file__`) |

---

## 7. Phase 1 Acceptance Criteria

- [x] Applicability Matrix completed for all 13 control areas (A–M).
- [x] Non-applicable requirements documented with justification.
- [x] Formal requirement access limitations recorded (AFTA, assessor checklist).
- [x] Traceability matrix maps requirements to actual code locations.
- [x] Gaps marked as Unknown rather than assumed.

**Next:** Proceed to Phase 2 (Threat Modeling) after user confirmation, OR if a Critical finding emerged during this mapping, remediate first.

**No code changes were made in Phase 1.** This is a documentation/mapping phase only.
