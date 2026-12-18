# Agent capability specification (AaaS)

Copy this template into `appcreation/work/<capability>/agent-spec.md` when designing or changing an autonomous AI agent.

## 1. Mission and tenant scope
- **Agent name & version:**
- **Accountable owner:**
- **Target tenants & roles permitted to invoke/review:**
- **Observable business outcome & baseline metric:**
- **Trigger mode:** On-demand (chat/voice/API), scheduled (cron), or event-driven (webhook/queue)

## 2. Tool authority matrix
| Tool name | Tier (`read_only` / `draft` / `external_write`) | Approval required? | Idempotency key | External system / blast radius |
|---|---|---|---|---|
| | | | | |

## 3. Data boundaries and guardrails
- **Permitted data sources (scoped by `tenant_id` & `role`):**
- **Strictly excluded data (never loaded into context for lower roles):**
- **Deterministic output guardrails (forbidden terms, excluded regions, PII/secret redaction):**
- **Untrusted inputs (scraped web pages, inbound emails, user uploads) and prompt-injection containment:**

## 4. Budgets, circuit breakers and fallback
- **Model(s) & fallback model:**
- **Max turns / max tool calls per run:**
- **Spend cap (per run / per tenant per day):**
- **Degraded behavior if LLM or external API is unavailable:**
- **Pause / kill-switch mechanism:**

## 5. Evaluation contract & release gate
- **Versioned prompt path:**
- **Eval dataset path & case count:**
- **Mandatory pass thresholds (safety = 100%, tool precision, task accuracy, p95 latency, max cost/task):**
- **Production success signals (human-override rate target, revisit date):**
