---
name: app-agent-runtime
description: Design and enforce bounded autonomy, tool permissions, human-in-the-loop approvals and idempotency for Agent-as-a-Service (AaaS) systems.
---

# Govern autonomous agent execution safely

An AaaS runtime turns probabilistic model outputs into real-world side effects. Enforce authority, approval and recovery in server-side code — never rely on prompt instructions alone.

## 1. Classify every tool by risk tier
Register every agent tool in an explicit server-side registry with a typed input schema and one of three authority tiers:
- **`read_only`**: Fetches tenant-scoped data (search, analytics, audit crawl). May auto-execute within rate and budget limits.
- **`draft`**: Creates or updates internal draft records (notes, briefs, proposed replies). May auto-execute with full audit logging.
- **`external_write`**: Triggers irreversible or external side effects (sending email/WhatsApp/LinkedIn, issuing quotes, charging cards, mutating production config). **Must enter the Approval Queue** unless the tenant owner has explicitly enabled a bounded auto-approve policy with hard caps.

## 2. Human-in-the-loop approval state machine
Model every gated action as a durable record transitioning strictly through:
`proposed -> approved -> executing -> executed` (or `rejected` / `expired` / `failed`).
- Require an explicit **idempotency key** on every `external_write` so network retries, scheduler restarts or double-clicks never send duplicate emails, quotes or charges.
- Bind every proposal to the exact `tenant_id`, `actor_role`, `agent_run_id`, `prompt_version` and `input_hash`. Approving a proposal must verify the payload has not changed since review.

## 3. Server-side guardrails and tenant isolation
- Scope all database queries, vector/RAG lookups and file reads by verified `tenant_id` and `role` **before** building model context. Never pass admin-only records (supplier costs, margins, secrets) into a lower-privilege context and expect the prompt to hide them.
- Run deterministic output guardrails (forbidden terms, excluded jurisdictions, PII/secret redaction) on **every** outbound channel — chat, voice/realtime, email, Telegram and webhooks — returning a clean blocked/redacted response rather than an unhandled server error.

## 4. Loop budgets and circuit breakers
Enforce hard runtime limits on every agent run:
- Maximum reasoning turns and maximum tool calls per run.
- Per-run and per-tenant daily/monthly **token, voice-minute and dollar spend caps**.
- Timeout and safe fallback behavior when an upstream LLM or external API fails, plus a per-tenant **pause / kill switch** that immediately halts scheduled and queued executions.
