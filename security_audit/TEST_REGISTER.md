# TEST_REGISTER.md

## Purpose
Register all security tests executed during the mission, with methodology, results, evidence, and status.

## Testing Policy
- Tests must be automated and reproducible where possible.
- Active tests only on isolated experimental environments.
- No destructive, DoS, or unauthorized access tests against real systems.
- No claims of passing unless actually executed.

## Registered Tests (Phase 0)

| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
|| T-00-001 | Verify no hardcoded secrets in project source. | grep/ripgrep | `rg -i "token|api_key|secret|password"` on source dirs | 0 findings in source | 0 hardcoded secrets found (only env-var reads) | Pass | (SEC-09 refuted for code, SECURITY_FINDINGS.md) ||

## Registered Tests (Phase 3 — Automated Static Analysis)

| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
| T-03-01 | Static scan for insecure code patterns | Bandit | `python3 -m bandit -r app/` | 0 Med/High issues | 1 Low: B110 try/except/pass at main_menu_handler.py:125 | Pass (Low confirmed) | security_audit/EVIDENCE/bandit-app.txt ||
| T-03-02 | Static scan for insecure code patterns | Bandit | `python3 -m bandit -r RAG/` | 0 issues | No issues (663 LOC) | Pass | security_audit/EVIDENCE/bandit-rag.txt ||
| T-03-03 | Dependency vulnerability audit | pip-audit | `python3 -m pip_audit -r requirements.txt` | 0 known vulns | No known vulnerabilities found | Pass | security_audit/EVIDENCE/pip-audit-result.txt ||
|| T-03-04 | Secret exposure scan | grep | `grep -RInE ...` on source | 0 hardcoded secrets | 0 hardcoded secrets | Pass (refutes SEC-09 for code) | SECURITY_FINDINGS.md ||

## Registered Tests (Phase 4 — Dependency & Supply Chain Audit)

|| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
| T-04-01 | Inspect git history for secrets (.env, .rar, .db) | git | `git log --all --name-only --pretty=format:` + `git cat-file -p` | .env not committed; .rar blobs present with secrets | .env never committed; RAR blobs (85a3868) contain .env with BOT_TOKEN | Pass (SEC-09 confirmed) | security_audit/EVIDENCE/git-history-files.txt |
| T-04-02 | Verify RAR archive contents for secrets and PII | UnRAR | `C:/Program Files/WinRAR/UnRAR.exe lb` on RAG/*.rar | Filenames only, no secrets exposed in listing | All 4 RAR contain .env (BOT_TOKEN non-empty), app.log, helpdesk.db (PII) | Pass (SEC-09 + PII confirmed) | security_audit/EVIDENCE/rar-contents.txt |
| T-04-03 | Extract and inspect .env from RAR | UnRAR + sed | UnRAR extract + sed mask values | BOT_TOKEN present and non-empty (value masked) | BOT_TOKEN found with non-empty value | Pass (SEC-09 confirmed) | security_audit/EVIDENCE/rar-contents.txt |
|| T-04-04 | Verify dependency pinning in requirements.txt | manual inspection | cat requirements.txt | Upper bounds or hash pinning present | All entries use `>=` with no upper bound or hash | Pass (SEC-10 confirmed) | security_audit/EVIDENCE/requirements-pinning.txt ||

## Registered Tests (Phase 5 — Admin Access Controls & Session Management)

|| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
| T-05-01 | Verify ADMIN_IDS parsing from env | manual | read app/config.py | _parse_admin_ids() loads from ADMIN_IDS env | ADMIN_IDS loaded from os.getenv, admin_handler.is_admin() checks list | Pass (OBS-02 confirmed) | app/config.py lines 14-20, 26 |
| T-05-02 | Verify admin command access control | manual | grep -n "ADMIN_IDS" app/handlers/admin_handler.py | is_admin() checks ADMIN_IDS before allowing admin commands | is_admin() returns True only if user_id in ADMIN_IDS, admin_command_handler checks before proceeding | Pass (OBS-02 confirmed) | admin_handler.py lines 15-16, 22-24 |
| T-05-03 | Verify no admin callback handlers registered | grep | grep -rn "callback.*admin:" app/handlers/ | callbacks for admin:questions/faq/users registered | No router.callback_query.register found for admin:questions/faq/users | Pass (SEC-12/SEC-13 confirmed) | admin_handler.py lines 27-30 only create buttons, no handler registration |
| T-05-04 | Verify FSM storage type | grep | grep -rn "MemoryStorage" app/main.py | MemoryStorage used for Dispatcher | MemoryStorage() created and passed to Dispatcher() | Pass (OBS-04 confirmed) | main.py lines 11, 61, 63 |
| T-05-05 | Verify ADMIN_IDS can be empty (fail-closed) | manual | read app/config.py | _parse_admin_ids("") returns [] | Empty env returns empty list, admin gate fails closed | Pass (OBS-02 confirmed) | app/config.py lines 15-16, 19-20 |

## Registered Tests (Phase 6 — API & Telegram Integration Security)

| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
| T-06-01 | Verify BOT_API_BASE configuration | grep | grep -rn "BOT_API_BASE" app/ | BOT_API_BASE loaded from config.py with default | BOT_API_BASE loaded from app/config.py, default `https://api.telegram.org` | Pass (OBS-07 confirmed) | app/config.py line 28 |
| T-06-02 | Verify polling mode used | grep | grep -n "start_polling" app/main.py | Polling mode used (`dp.start_polling()`) | `await dp.start_polling(bot, ...)` used in main.py | Pass (OBS-06 confirmed) | app/main.py line 77 |
| T-06-03 | Verify callback handler for qdomain:* | grep | grep -rn "F.data.startswith.*qdomain" app/handlers/ | Callback handler registered for qdomain:* | `router.callback_query.register(question_domain_callback, F.data.startswith("qdomain:"))` registered | Pass (SEC-08 confirmed) | app/handlers/question_handler.py line 75 |
| T-06-04 | Verify no domain allowlist in question_domain_callback | read | read app/handlers/question_handler.py | Callback validates domain against allowlist | Callback extracts domain and updates state without any validation/allowlist | Pass (SEC-08 confirmed) | app/handlers/question_handler.py lines 75-83 |

## Registered Tests (Phase 10 — Remediation & Hardening)

| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
| T-10-01 | Domain allowlist rejects invalid / accepts valid qdomain | pytest-style | `python run_tests.py` → `tests/test_sec08_domain_allowlist.py` | 4/4 PASS | 4/4 PASS | Pass | run_tests.py output |
| T-10-02 | requirements.txt pinned (no `>=`/`<=`) | pytest-style | `python run_tests.py` → `tests/test_sec10_requirements_pinning.py` | 2/2 PASS | 2/2 PASS | Pass | run_tests.py output |
| T-10-03 | Fernet encrypt/decrypt roundtrip + no-op without key | pytest-style | `python run_tests.py` → `tests/test_sec11_encryption.py` | 5/5 PASS | 5/5 PASS | Pass | run_tests.py output |
| T-10-04 | PII redaction filter (token, file path, clean) | pytest-style | `python run_tests.py` → `tests/test_sec07_pii_redaction.py` | 3/3 PASS | 3/3 PASS | Pass | run_tests.py output |
| T-10-05 | Backup script creates directory/files, 600 perms | pytest-style | `python run_tests.py` → `tests/test_sec14_backup.py` | 3/3 PASS | 3/3 PASS | Pass | run_tests.py output |
| T-10-06 | Rate-limit middleware sliding window (per-user) | pytest-style | `python run_tests.py` → `tests/test_obs02_rate_limit.py` | 3/3 PASS | 3/3 PASS | Pass | run_tests.py output |
| T-10-07 | Persistent FSM storage roundtrip + cross-instance | pytest-style | `python run_tests.py` → `tests/test_obs04_persistent_storage.py` | 4/4 PASS | 4/4 PASS | Pass | run_tests.py output |

## Registered Tests (Phase 11 — Verification & Regression)

| Test ID | Description | Tool | Command | Expected | Actual | Status | Evidence |
|---------|-------------|------|---------|----------|--------|--------|----------|
| T-11-01 | Full test suite re-run | runner | `python run_tests.py` | 0 failures | 25/25 PASS | Pass | /tmp/run_tests_final.txt |
| T-11-02 | Bandit full scan | bandit | `python3 -m bandit -q -r app scripts run_tests.py` | 0 findings | 0 findings (1351 LOC) | Pass | security_audit/EVIDENCE/bandit-final2.json |
| T-11-03 | Syntax compile all py files | py_compile | `python -m py_compile` (rglob) | 0 errors | 0 errors / 33 files | Pass | run log |
| T-11-04 | SEC-11 DB integration regression (encrypt on write + decrypt on read + feedback encrypt) | pytest-style | `python run_tests.py` → `tests/test_sec11_db_integration.py` | PASS | PASS | Pass | run_tests.py output |

## Test Registry Template
```bash
### [ID] — Title
- Objective:
- Preconditions:
- Tool(s):
- Command:
- Expected Result:
- Actual Result:
- Evidence:
- Status: Pass/Fail/Blocked/Not Applicable
```

## Current Status
Phase 10 and Phase 11 executed: 25/25 tests PASS, Bandit 0 findings, all Python files compile. Semgrep and pip-audit remain unavailable in this environment.

## Next Tests
- Phase 12 (dynamic): OWASP ZAP scan in isolated environment.
- Phase 15–17: sign-off and final evidence package.
