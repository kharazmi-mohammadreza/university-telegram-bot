# RISK_REGISTER.md

## Purpose
Track identified risks, their likelihood, impact, and mitigation status.

## Risk Matrix (current, after Phase 11)

| Risk ID | Risk | Likelihood | Impact | Risk Score | Mitigation | Status |
|---------|------|-----------|--------|-----------|------------|--------|
| R-01 | Admin authorization based only on ADMIN_IDS env var; if env leaked/compromised, full admin access. | Medium | High | Medium | `.env` perms 600; no secrets in repo/log (verified); PII filter prevents leakage. | Mitigated |
| R-02 | No rate limiting enforced → abuse/DoS by message flooding. | Low | Medium | Low | `RateLimitMiddleware` registered on `dp.message` + `dp.callback_query` (default 20/min per user). | **Remediated (OBS-02/03)** |
| R-03 | Salary calculation data may be outdated/misused → financial misinformation risk. | Low | Medium | Low | Disclaimer exists; verify calculations against official tables. | Accepted |
| R-04 | MemoryStorage FSM → state loss on restart; users mid-flow get confused. | Low | Low | Low | `SqliteStorage` persisted to `fsm_state.db`; fallback to MemoryStorage. | **Remediated (OBS-04)** |
| R-05 | RAR archives in RAG/ contain copies of project code; could leak secrets if published. | Low | High | Medium | RAR blobs purged from git history; `.gitignore` excludes `RAG/*.rar`. **Rotate BOT_TOKEN if RAR ever pushed to remote.** | **Remediated (SEC-09)** |
| R-06 | Bot API base URL configurable; misconfiguration sends token to wrong endpoint. | Low | High | Medium | Default is `https://api.telegram.org`; documented in config.py; warn on non-standard base. | Mitigated |
| R-07 | Logging to app.log may capture user data / sensitive info. | Low | Medium | Low | `PIIRedactionFilter` attached to handler and logger; redacts token, password, secret, api key, username, phone, file paths. | **Remediated (SEC-07)** |
| R-08 | No authentication of users beyond platform identity; any Telegram user can submit questions. | Low | Low | Low | By design (public helpdesk); no PII leak between users. | Accepted |
| R-09 | Questions stored with body text; PII retention/data lifecycle undefined. | Low | Medium | Low | `questions.body` and `feedback.comment` encrypted with Fernet; backup script with 600 perms. | **Remediated (SEC-11)** |
| R-10 | Dependency versions not pinned exactly; supply chain drift. | Low | Medium | Low | All deps pinned `==` (aiogram, aiosqlite, python-dotenv, python-docx, openpyxl, cryptography). | **Remediated (SEC-10)** |
| R-11 | Admin callback handlers not implemented → admin panel inaccessible (SEC-12/SEC-13). | Medium | High | **High** | Out of scope for this mission; admin panel remains broken (documented limitation). | Open (deferred) |
| R-12 | FSM MemoryStorage → state loss on restart (OBS-04). | Low | Low | Low | Same as R-04. | **Remediated** |
| R-13 | Arbitrary domain accepted via qdomain:<X> without allowlist (SEC-13). | Low | Low | Low | `QUESTION_DOMAINS` allowlist added; invalid domains rejected with warning log. | **Remediated (SEC-08)** |
| R-14 | Secrets exposure in RAR archives (BOT_TOKEN, app.log, helpdesk.db PII). | Low | High | Medium | RAR removed from git; local files excluded by `.gitignore`. **Rotate BOT_TOKEN.** | **Remediated (SEC-09)** |
| R-15 | Database plaintext PII at rest. | Low | High | Low | Field-level Fernet encryption enabled. | **Remediated (SEC-11)** |

## Statuses Legend
- **Remediated**: finding fully fixed and verified (test + Bandit).
- **Mitigated**: residual risk reduced by existing controls.
- **Accepted**: residual risk explicitly documented and acceptable.
- **Open**: risk remains unmitigated (tracked).
- **Deferred**: out of scope for this mission; tracked for future work.

## Notes
- Risk scores use rough Likelihood × Impact matrix (High=High×High).
- Accepted risks are documented with justification in `SECURITY_FINDINGS.md`.
- Phase 11 introduced two SEC‑11 regression fixes (decrypt-on-read + feedback encryption) — see `CHANGELOG.md`.
