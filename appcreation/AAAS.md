# Agent-as-a-Service (AaaS) engineering guide

AppCreation supports two project profiles so classic software stays lean while autonomous AI products get the extra safety, evaluation and governance controls they require:

| Profile | Flag | Intended for |
|---|---|---|
| **Standard** *(default)* | `--profile standard` | Classic web, mobile, desktop, data and API applications (includes the `designer` role and `ui-ux` skill). |
| **AaaS** | `--profile aaas` | Multi-tenant **Agent-as-a-Service** platforms and applications with autonomous tool-calling agents, background loops, or voice/chat operators. |

Initialize an AaaS project with:

```powershell
python appcreation.py init "D:\path\to\your-aaas-app" --provider both --profile aaas
```

Classic projects continue to use `python appcreation.py init "D:\path\to\your-app" --provider both` with zero AaaS overhead.

## What `--profile aaas` adds

| Component | Purpose |
|---|---|
| `AAAS.md` | This guide to AaaS architecture, bounded autonomy and release gating |
| `skills/agent-runtime/SKILL.md` | Tool authority tiers (`read_only`, `draft`, `external_write`), approval state machine, idempotency keys, server-side guardrails and spend circuit breakers |
| `skills/ai-evals/SKILL.md` | Versioned prompts, golden datasets, tool-use & safety evals, release thresholds and production human-override tracking |
| `templates/agent-spec.md` | Standard specification for any autonomous agent capability |

Existing skills also include AaaS-ready sections that activate when AI agents are present:
- **`skills/ui-ux/SKILL.md`**: Approval Inbox, Agent Run Timeline, Tool-Call Transparency and Bounded Autonomy UX patterns.
- **`skills/security-test/SKILL.md`**: Indirect prompt injection, tool-call privilege escalation, cross-tenant memory/RAG leakage and spend-cap abuse testing.
- **`skills/observability/SKILL.md`**: Per-run agent traces, per-tenant token/voice cost metering, spend caps and human-override rate monitoring.

## Core AaaS engineering principles

1. **Bounded autonomy in code, never prompts alone.** Every tool is classified as `read_only`, `draft`, or `external_write`. External side effects (sending emails, issuing quotes, publishing posts, spending money) pass through a durable approval queue (`proposed -> approved -> executed`) with idempotency keys.
2. **Tenant and role isolation before context assembly.** Filter database rows, files and retrieval results by verified `tenant_id` and `role` in server code before constructing any prompt. Apply deterministic output guardrails across every channel (chat, voice/realtime, messaging bots, webhooks).
3. **Product-level evals alongside unit tests.** Deterministic tests (`appcreation.py check`) verify code and contracts; AI evals (`skills/ai-evals/SKILL.md`) verify prompt quality, tool precision and zero guardrail leaks before `lifecycle.py` promotes a release.
4. **Observable unit economics.** Record token/voice usage and estimated cost per tenant and per run, enforce hard daily/run spend caps, and track the human-override rate so poor agent behavior is caught early.

## Runnable reference blueprint

See [`examples/aaas/`](examples/aaas/README.md) for a minimal, dependency-free Python + SQLite (WAL mode) reference implementation of a tool registry, approval queue, idempotent executor, guardrail enforcer and per-tenant spend cap — exercised automatically by `python appcreation.py verify`.
