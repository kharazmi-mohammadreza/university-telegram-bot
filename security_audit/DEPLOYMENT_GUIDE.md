# PHASE 11 — DEPLOYMENT GUIDE

**Target:** University Smart Helpdesk Bot (Telegram Bot)
**Status:** Complete (as of Phase 11 verification run on 2026-12-10)

## Purpose

Provide an operator-ready, step‑by‑step deployment and operational hardening
guide for the now‑hardened bot, based on the final Phase 10 remediation results
and Phase 11 final verification.

## 1. Prerequisites

- Python **3.12** (project runs on `C:\Users\Xwo\AppData\Local\Programs\Python\Python312\python.exe`).
- Required packages (all pinned in `requirements.txt`):
  - `aiogram==3.31.0`
  - `aiosqlite==0.22.1`
  - `python-dotenv==1.2.4`
  - `python-docx==1.2.0`
  - `openpyxl==3.1.5`
  - `cryptography==51.0.1`

```bash
python -m pip install -r requirements.txt
```

- **Environment variable**: `DATABASE_ENCRYPTION_KEY`
  - Required for field‑level encryption (SEC‑11).
  - Generate a valid key (32‑byte url‑safe base64):
    ```python
    from cryptography.fernet import Fernet
    print(Fernet.generate_key().decode())   # set as DATABASE_ENCRYPTION_KEY
    ```
  - If unset, encryption is a graceful no‑op (legacy plaintext) — not recommended
    for production.

- `BOT_TOKEN` (Telegram token) and `ADMIN_IDS` must be set in `.env`.

## 2. Secure File Permissions

| File | Required mode | Action |
|------|---------------|--------|
| `.env` | `600` (rw‑------) | `chmod 600 .env` |
| `data/helpdesk.db` | `600` (rw‑------) | `chmod 600 data/helpdesk.db` |
| `app.log` | `600` (rw‑------) | `chmod 600 app.log` |
| `backups/` | `700` (rwx------) | handled by script |

> Note: on Windows, POSIX chmod bits are limited; the backup script already
> handles this gracefully (`_secure_permissions` ignores unsupported cases).

## 3. Backup Procedure (SEC‑14)

```bash
python3 scripts/backup.py
```

- Backs up: `.env`, `data/helpdesk.db`, `app.log`.
- Output location: `backups/<timestamp>_<filename>`.
- Backup files are created with owner‑only read/write permissions.

## 4. Persistent FSM Storage (OBS‑04)

- Bot now uses `SqliteStorage` (`app/middlewares/sqlite_storage.py`) persisted to
  `fsm_state.db` (next to the DB file).
- Falls back to `MemoryStorage` only if persistence fails.
- State survives bot restarts.

## 5. Rate Limiting (OBS‑02 / OBS‑03)

- `RateLimitMiddleware` registered on `dp.message` and `dp.callback_query`.
- Default limit: `settings.rate_limit_per_minute` (default **20**).
- Per‑user sliding window.

## 6. PII Redaction (SEC‑07)

- `PIIRedactionFilter` attached to the logger handler and logger.
- Redacts token, password, secret, api key, username, phone, file paths.

## 7. Execution

```bash
python3 app/main.py
```

## 8. Verification Checklist

1. `python run_tests.py` → **ALL TESTS PASSED** (25/25).
2. `python3 -m bandit -q -r app scripts run_tests.py` → **0 findings**.
3. Confirm `.env` / DB permissions.
4. Confirm backup created files with 600 perms.

## 9. Rollback

- Restore files from latest backup in `backups/`.
- Restore previous code from git history if a patch introduced regression.

---

**End of Phase 11 Deployment Guide.**
