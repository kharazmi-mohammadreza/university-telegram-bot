# THREAT_MODEL.md — Phase 2: Threat Modeling

## Mission Phase: Phase 2
**Status:** In Progress  
**Methodology:** STRIDE + Data Flow Analysis, grounded in actual code (Phase 0/1 verified source locations)  
**Threat input model:** All bot messages, callback queries, and commands are treated as **untrusted**. Callback data is treated as **attacker-controlled** (a modified client can emit arbitrary `callback_data`).

---

## 1. Actors

| Actor | Trust Level | Capability |
|-------|-------------|------------|
| End user (Telegram) | Untrusted | Send messages, append/tap inline buttons, invoke commands, submit question bodies, run salary flows, search FAQ. |
| Admin user | Semi-trusted | Everything an end user can + uses `/admin` panel (gated by `ADMIN_IDS`). |
| Operator (ops) | Trusted | Runs `seed_faq.py`, edits `.env`, manages files/DB on host. |
| Telegram platform | Trusted transport | Delivers Updates; authenticates bot token; enforces platform-level limits. |
| Attacker (external) | Untrusted | May craft arbitrary Update/callback payloads if they control the client or obtain the token; may flood messages. |

---

## 2. Assets (Sensitivity)

| Asset | Where | Why it matters |
|-------|-------|----------------|
| Bot API token | `.env` → `BOT_TOKEN` | Full bot control if leaked. |
| Admin IDs | `.env` → `ADMIN_IDS` | Admin panel access boundary. |
| User questions (body) | SQLite `questions.body` | Potential PII; user-submitted untrusted text. |
| Platform user IDs / usernames | SQLite `users`, `questions` | Identity linkability. |
| Question tracking IDs | SQLite `questions.tracking_id` | Cross-user lookup key. |
| FAQ content | `RAG/faq_structured.json` + SQLite | Official regulation answers; integrity matters. |
| Salary formulas/tables | `RAG/*_salary.py`, `.xlsx` | Institutional data; incorrect output = misinformation. |
| App logs | `app.log` | May echo user data / operational detail. |
| SQLite DB file | `data/helpdesk.db` | Aggregate PII + content. |
| RAR archives | `RAG/*.rar` | May embed copies of code/secrets. |

---

## 3. Entry Points & Trust Boundaries (from actual code)

| EP-ID | Entry Point | Code location | Untrusted input | Boundary crossed |
|-------|------------|---------------|-----------------|------------------|
| EP-1 | `/start`, `/admin`, `/staff_salary`, `/faculty_salary`, `/cancel` commands | `main_menu_handler.py`, `admin_handler.py`, `RAG/*_salary.py` | Command text/args | User → Bot (TB-1) |
| EP-2 | Main menu text selection | `main_menu_handler.py:98-103` | message.text | User → Bot |
| EP-3 | Callback queries (menu/faq/question/salary) | all handlers | `callback.data` (attacker-controllable) | User → Bot |
| EP-4 | Question submission body | `question_handler.py:51-70` | message.text (free text) | User → Bot → DB (TB-3) |
| EP-5 | FAQ search query | `faq_handler.py:349-409` | message.text (free text) | User → Bot |
| EP-6 | Salary `paye` input | `RAG/faculty_salary.py:343-366`, `staff_salary.py:475-505` | message.text (numeric) | User → Bot |
| EP-7 | Env/config ingestion | `config.py` | `.env` values | Ops → Bot (TB-5) |
| EP-8 | Docx/xlsx seed | `seed_faq.py`, `faq_service.seed_from_docx` | file contents | Ops → DB (TB-4) |
| EP-9 | Outbound Bot API calls | `main.py:54-81` | — (bot token, base URL) | Bot → API (TB-2) |

---

## 4. STRIDE Analysis per Component

### 4.1 Message/Command Handlers (EP-1, EP-2)
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Spoofing | Impersonate admin via crafted ID | No | Platform authenticates sender; `ADMIN_IDS` checked server-side. Safe unless token leaked. |
| Tampering | Modify command args | Partial | Command handlers ignore args; no injection surface observed. |
| Repudiation | Deny invoking admin command | Yes | **No audit log** of admin usage → repudiation possible. |
| Information Disclosure | Error leak | Low | `main_menu` generic errors; OK. |
| DoS | Command flood | Yes | **No rate limiting** → flood possible. |
| Elevation | Access admin without being admin | No | `is_admin()` gate is **fail-closed** (empty `ADMIN_IDS` ⇒ nobody is admin). |

### 4.2 Callback Query Handlers (EP-3) — attacker-controlled `callback_data`
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Tampering | Crafted `callback_data` to reach unexpected branch | Partial | `main_menu_handler` validates category ∈ list; `faq_handler` uses dict `.get` with bounds checks; salary handlers use structured `CallbackData` + `try/except ValueError`. Robust baseline. |
| Tampering | Arbitrary `domain` injected via `qdomain:<X>` | **Yes** | `question_domain_callback` stores `parts[1]` with **no allowlist check** → arbitrary domain persisted (data-integrity, not SQLi). |
| Information Disclosure | Callback reveals other users' data | No | Callbacks are per-user; no cross-user reads in callbacks. |
| DoS | Callback flood / spinner | Low | `callback.answer()` usually called; unhandled admin callbacks (`admin:*`) have **no handler** → dead buttons. |
| Elevation | Bypass FSM gating via callback when not in state | No | Salary callbacks filter on `FacultyStates/StaffStates`; out-of-state callbacks ignored. |

### 4.3 Question Submission Flow (EP-4 → DB)
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Tampering | SQL injection via body/domain | No | Parameterized `?` queries in `create_question`. |
| Information Disclosure | PII stored plaintext | Yes | `body`, `platform_user_id` stored unencrypted in SQLite. |
| DoS | Oversized question body | **Yes** | `MAX_QUESTION_LENGTH` config exists but **not enforced** in handler → unbounded body stored. |
| Tampering | Arbitrary domain stored | Yes | See 4.2 (no allowlist). |
| Repudiation | No record of who changed question status | Yes | Status changes not audited. |

### 4.4 FAQ Search (EP-5) — reflected into HTML message
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Tampering / XSS-like | User query reflected into HTML message unescaped | **Yes** | `faq_search_query_handler:404` builds `f"...«{query}»..."` with `parse_mode="HTML"`. A query containing `<b>`, `<a href=...>`, etc. is rendered by the platform HTML parser → **HTML/markup injection** (phishing links, formatting break). |
| Information Disclosure | Search result leaks other users' data | No | Searches static FAQ JSON only. |
| DoS | Very long query | Low | No explicit length cap on search input (min 2 only). |

### 4.5 Salary Flows (EP-6)
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Tampering | Injection via `paye` | No | `validate_paye`/`paye_range` + `Decimal` math; non-digit rejected. Solid. |
| Information Disclosure | Salary PII persisted | No | Results returned in-chat, **not stored**. Good minimization. |
| Tampering | Misleading salary output | Yes (inherent) | Results are estimates; disclaimers vary; must not be presented as official. |
| DoS | Loop/flood calc | Yes | No rate limit on repeated calculations. |

### 4.6 Config / Secrets (EP-7)
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Information Disclosure | Token leaked in logs/repo/RAR | Possible | Token read from env (good) but `app.log`, `.rar` archives, git history must be verified clean. |
| Tampering (of transport target) | `BOT_API_BASE` misconfigured to attacker host → token exfiltration | **Possible** | `BOT_API_BASE` is free-form env value; no allowlist. A wrong value sends the token to that endpoint. |
| Spoofing (of API) | Pointing to malicious API server | Possible | Same as above; TLS protects transit but not a deliberately wrong trusted-looking base. |

### 4.7 Seed Script (EP-8)
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Tampering | Malicious docx path / content | Low | Operator-run, path from config not user input; docx is trusted ops input. |
| DoS | Huge docx | Low | No size limit, but ops-controlled. |

### 4.8 Outbound API (EP-9)
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Information Disclosure | Token in transit | No | HTTPS (aiogram default TLS). |
| DoS | Telegram platform rate limit / flood control unhandled | Partial | No explicit handling of flood-control → possible temporary ban on abuse. |

### 4.9 Storage (DB) & Logs
| STRIDE | Threat | In code? | Assessment |
|--------|--------|----------|------------|
| Information Disclosure | Plaintext PII at rest | Yes | No encryption at rest (SQLite). |
| Tampering | Direct file edit by local user | Yes (inherent) | OS file permissions must protect DB. |
| Repudiation | No audit trail | Yes | No security-event log. |

---

## 5. Threat Scenario Register (prioritized)

Legend P = Priority (Critical/High/Medium/Low). Likelihood × Impact used to prioritize.

| T-ID | Threat | Component | Likelihood | Impact | Priority | Maps to future Finding |
|------|--------|-----------|-----------|--------|----------|------------------------|
| T-01 | HTML/markup injection via FAQ search query reflected in HTML message | EP-5 / faq_handler:404 | High | Medium | **High** | SEC-07 (Input Validation) |
| T-02 | No rate limiting → message/callback/command flood (abuse/DoS) | EP-1/2/3/5/6 | High | Medium | **High** | SEC-05 (Availability) |
| T-03 | Unbounded question body (MAX_QUESTION_LENGTH not enforced) | EP-4 | High | Medium | **Medium** (High if size abuse) | SEC-06 (Availability/Input) |
| T-04 | `BOT_API_BASE` free-form → token exfiltration if misconfigured | EP-7/9 | Low | High | **Medium** | SEC-08 (Config) |
| T-05 | Secrets possibly present in `app.log` / `.rar` / git history | EP-7 / RAG | Medium | High | **High** | SEC-09 (Secrets) |
| T-06 | Plaintext PII at rest in SQLite | DB | Medium | Medium | **Medium** | SEC-11 (Data Protection) |
| T-07 | No audit logging of admin actions / status changes | admin/db | Medium | Medium | **Medium** | SEC-12 (Logging) |
| T-08 | Dependencies unpinned (`>=`) → supply-chain drift / vulnerable transitive deps | requirements | Medium | Medium | **Medium** | SEC-10 (Dependencies) |
| T-09 | Arbitrary `domain` accepted via `qdomain:<X>` (no allowlist) | EP-3 | Medium | Low | **Low** | SEC-13 (Business Logic) |
| T-10 | No security-event logging / monitoring | logging | Medium | Medium | **Medium** | SEC-12 |
| T-11 | MemoryStorage FSM → state loss on restart (users stuck mid-flow) | main.py | Medium | Low | **Low** | (Availability, informational) |
| T-12 | No backup/restore procedure for DB | deployment | Medium | Medium | **Medium** | SEC-14 (Deployment) |
| T-13 | `.env` / DB file OS permissions not enforced | deployment | Medium | High | **Medium** | SEC-14 |
| T-14 | Admin panel callbacks (`admin:*`) have no handlers → dead UI (not a vuln, incomplete) | admin_handler | High | Low | **Informational** | (not security) |
| T-15 | Salary output presented as authoritative | salary | Low | Medium | **Low** | (misinfo disclaimer) |
| T-16 | No idempotency on question submission → accidental duplicate spam | EP-4 | Low | Low | **Informational** | SEC-13 |

---

## 6. Prioritized Threat List (execution order)

### Critical
- None identified at Phase 2. (No confirmed token leak or unauthenticated admin access.)

### High (fix first when entering remediation)
1. **T-01** — HTML/markup injection via reflected FAQ search query.
2. **T-02** — Missing rate limiting (abuse/DoS).
3. **T-05** — Potential secret exposure in logs / RAR / git history (verify + remediate).

### Medium
4. **T-03** — Enforce `MAX_QUESTION_LENGTH`.
5. **T-04** — Validate/allowlist `BOT_API_BASE`.
6. **T-06** — PII at rest (document risk; encrypt or minimize).
7. **T-07 / T-10** — Audit logging + security events.
8. **T-08** — Pin dependency versions / audit CVEs.
9. **T-12 / T-13** — Backup + file-permission hardening.

### Low / Informational
10. **T-09** — Domain allowlist. **T-11** — persistent FSM. **T-15** — salary disclaimer. **T-16** — idempotency. **T-14** — dead admin callbacks.

---

## 7. Threat → Requirement Traceability

| Threat | Requirement area (Phase 1) |
|--------|----------------------------|
| T-01 | C-4 XSS / sanitization; H-3 log injection adjacent |
| T-02 | B-5 / J-1 / J-2 rate limiting |
| T-03 | C-7 length limits; J-3/J-5 |
| T-04 | F-2 env; M-6 secure API connection |
| T-05 | F-3 hardcoded secrets; F-4 git; G-5 supply chain |
| T-06 | D-1/D-2 PII + encryption at rest |
| T-07 | H-1/H-5 security logging |
| T-08 | G-1/G-2 dependencies |
| T-09 | I-2/I-3 business logic |
| T-12/T-13 | L-4/L-6 deployment |

---

## 8. Phase 2 Acceptance Criteria
- [x] Entry points, trust boundaries, and sensitive assets mapped from actual code.
- [x] STRIDE applied to each major component.
- [x] Threat Scenario Register with likelihood/impact/priority and future Finding IDs.
- [x] Prioritized execution order (Critical/High first).
- [x] Threat → requirement traceability.

**No code changes made in Phase 2.** Documentation only.

**Note:** Concrete exploitation and confirmation of each threat (with test evidence) occurs in Phases 3–12. This phase produces the prioritized hypotheses that drive static analysis and remediation.
