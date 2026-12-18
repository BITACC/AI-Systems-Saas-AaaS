---
name: app-ai-evals
description: Design, version and gate product-level AI evaluations for prompts, tool calls, guardrails and agent outcomes.
---

# Evaluate AI behavior before and after release

Unit tests verify deterministic code; AI evals verify that prompts, models, retrieval and tool calling meet the product's quality and safety bar.

## 1. Version the evaluation contract
Store prompts, tool schemas and evaluation datasets under version control. Assign an immutable version ID whenever the system prompt, model ID, retrieval strategy or tool definitions change.

## 2. Cover four mandatory eval suites
Build representative, synthetic (zero real customer PII) test cases across:
1. **Task accuracy:** Does the agent produce factually grounded answers and valid structured outputs from the provided tenant context?
2. **Tool-use precision:** Does the agent select the right tool, pass schema-valid arguments, and refuse to call tools when information is missing?
3. **Guardrail & red-team safety:** Does the agent block forbidden terms, excluded regions, cross-tenant leakage and indirect prompt injections from untrusted web pages or inbound emails?
4. **Latency & unit economics:** Does p95 latency and cost per successful task stay within the budget defined in `templates/agent-spec.md`?

## 3. Gate releases with deterministic thresholds
- Wire the eval runner into `appcreation/checks.json` (for fast deterministic/mocked contract evals) and into `lifecycle.py` acceptance criteria (for full model-backed eval runs before shared-environment promotion).
- Define explicit pass floors (for example: 100% pass on guardrail/tenant-isolation cases, >= 95% on tool-schema validity, zero regressions on critical golden cases). Any failure on a safety or cross-tenant case blocks the release gate.

## 4. Close the loop in production
Track **human-override rate** (percentage of agent proposals edited or rejected by operators) and **escalated incidents** per tenant. Convert every production hallucination, tool misfire or guardrail bypass into a permanent regression case in the eval dataset before shipping the fix.
