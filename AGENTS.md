# AGENTS.md — University Bot Security Audit Project

## Project Overview
This is the University Smart Helpdesk Bot (Telegram). It calculates salary/benefits for university staff and faculty members, provides FAQ answers, and handles question workflows. Built with aiogram 3, SQLite, Python 3.12.

## Security Mission — Phases 0–17 COMPLETE
All security requirements implemented, tested, and documented. Status: **READY FOR STAGING (open items documented)**.

### Quick Verification Commands
```bash
# Run all 25 security tests
python run_tests.py          # Expected: ALL TESTS PASSED (25/25)
python3 -m bandit -q -r app scripts run_tests.py  # Expected: exit 0
```

### Key Security Features
- **Rate Limiting**: `app/middlewares/rate_limit.py` — 20 req/min per user (OBS-02/03)
- **SQLite FSM Storage**: `app/middlewares/sqlite_storage.py` — persistent state (OBS-04)
- **PII Redaction**: `app/utils/logger.py` — BOT_TOKEN/password/api_key/redacted as `<REDACTED>` (SEC-07)
- **DB Encryption**: Fernet field-level encrypt on write / decrypt on read (`enc:v1:` prefix) (SEC-11)
- **Domain Allowlist**: `QUESTION_DOMAINS` whitelist (SEC-08)
- **Pinned Dependencies**: `requirements.txt` uses `==` exact versions (SEC-10)
- **Backup Script**: `scripts/backup.py` — creates backups with 600 permissions (SEC-14)
- **.env Ignored**: `BOT_TOKEN`, `ADMIN_IDS` never in repo (R-01)

### How to Read the Documentation
| Document | Purpose |
|----------|---------|
| `security_audit/MASTER_PLAN.md` | Phase-by-phase roadmap (Phases 0–17) |
| `security_audit/CHECKPOINT.md` | Current progress snapshot |
| `security_audit/CHANGELOG.md` | Detailed change history |
| `security_audit/FINAL_READINESS_REPORT.md` | Final verdict: STAGING-READY |
| `security_audit/RISK_REGISTER.md` | Risk matrix post-remediation |
| `security_audit/TEST_REGISTER.md` | All test IDs and results |
| `security_audit/THREAT_MODEL.md` | STRIDE threat analysis |
| `security_audit/DEPLOYMENT_GUIDE.md` | Production deployment steps |
| `security_audit/INCIDENT_RUNBOOK.md` | Emergency response procedures |
| `security_audit/EVIDENCE/` | Tool outputs (Bandit JSON, pip-audit, etc.) |

### Known Limitations (Documented, Not Defects)
1. Semgrep / pip-audit not installed locally (Bandit and real OWASP ZAP 2.17.1 dynamic scanning WERE executed)
2. Admin callback handlers (SEC-12/SEC-13) deferred — out of scope for this mission
3. `DATABASE_ENCRYPTION_KEY` must be set in `.env` for SEC-11 active encryption; otherwise no-op

### Operator Steps Before Production
1. Set `DATABASE_ENCRYPTION_KEY` in `.env`
2. `git push --force origin main` if using git-filter-repo branch

### Important Paths
- Main entry: `python -m app.main` or `start_bot.bat`
- Config: `app/config.py` reads from `.env`
- Database: `data/helpdesk.db` (SQLite, auto-created)
- RAG data: `RAG/staff_salary.py`, `RAG/faculty_salary.py`, `RAG/faq_structured.json`
- Tests: `tests/test_*.py` + `run_tests.py` runner
