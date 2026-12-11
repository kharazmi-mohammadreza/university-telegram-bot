# INCIDENT RUNBOOK — Security Operations

**Status:** Draft (Phase 11)

## Purpose
Operational response procedures for security incidents observed in the University
Smart Helpdesk Bot.

## Scenarios

### 1. Secret Exposure (SEC‑09 / R‑05)

- Immediate: rotate `BOT_TOKEN`.
- Delete/overwrite `RAG/*.rar` archives.
- Purge git history (`git filter-repo`) and force‑push to `origin`.
- Notify users whose data may have been exposed.

### 2. PII Leak in logs (SEC‑07 / OBS‑07)

- Stop writing to `app.log` (or restrict file perms to `600`).
- Rotate the bot token if leaked.
- Review backups in `backups/`; delete outdated copies.

### 3. Abuse / DoS (SEC‑05 / OBS‑02/03)

- Rate limiter automatically engages.
- Temporarily disable admin commands via `ADMIN_IDS` empty (fail‑closed).
- Restart bot to reset in‑memory state.

### 4. Database compromise (SEC‑11)

- If DB file is modified/exfiltrated: rotate `DATABASE_ENCRYPTION_KEY`,
  restore from latest clean backup in `backups/`.

## Escalation

- Any unresolved finding → open a task in `MASTER_PLAN.md` with acceptance
  criteria and bounded retry policy.

---

*End of incident runbook.*
