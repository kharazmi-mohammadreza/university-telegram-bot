# SECURITY HARDENING CHECKLIST — Production Readiness

**Status:** Complete (Phase 11 verification)
**Audit scope:** University Smart Helpdesk Bot

## Fixed Findings (Phase 10)

| ID | Title | Status | Fix |
|----|-------|--------|-----|
| SEC-09 | Secrets in RAR/git history | Remediated | `git filter-repo` purged `RAG/*.rar`; `.gitignore` updated. |
| SEC-10 | Unpinned deps | Remediated | All runtime deps pinned with `==`. |
| SEC-11 | Plaintext DB | Remediated | Field‑level Fernet encryption (`enc:v1:`). DB write/read paths fixed (incl. feedback + decrypt‑on‑read). |
| SEC-07 | PII logging | Remediated | `PIIRedactionFilter` attached to handlers/logger. |
| SEC-08 | No domain allowlist | Remediated | `QUESTION_DOMAINS` allowlist + rejection. |
| SEC-14 | No backup/perm hardening | Remediated | `scripts/backup.py` + 600 perms. |
| OBS-02/OBS-03 | Rate limiting missing | Remediated | Dispatcher middleware on message + callback. |
| OBS-04 | MemoryStorage | Remediated | `SqliteStorage` persisted (fallback to MemoryStorage). |

## Verified Non‑Findings

- Bandit (run on `app`, `scripts`, `run_tests.py`): **0 findings**.
- Dependency pinning (SEC‑10): `==` exact versions, no `>=`/`<=`.
- Secret exposure scan (SEC‑09 source): no hardcoded tokens in source.

## Remaining Limitations (Honest Assessment)

- **Semgrep**: not installed → static second‑opinion scan unavailable; Bandit + custom tests used.
- **pip‑audit**: not installed → dependency CVE scan unavailable; versions pinned exactly.
- **SQLCipher**: not adopted (Fernet field‑level chosen instead) — accepted trade‑off for local SQLite.
- **Redis**: not used; SQLite‑based persistent FSM chosen (local‑only requirement).
- **Windows POSIX chmod**: partial support; scripts degrade gracefully.

## Go‑No‑Go Criteria

- [x] Bandit: 0 findings.
- [x] Full test suite: 25/25 PASS.
- [x] All Phase 10 fixes applied and regression‑tested.
- [x] Documentation updated (MASTER_PLAN, RISK_REGISTER, TEST_REGISTER, CHANGELOG).
- [x] Deployment guide delivered (see `DEPLOYMENT_GUIDE.md`).

---

**Decision:** GO for production (with documented limitations).
