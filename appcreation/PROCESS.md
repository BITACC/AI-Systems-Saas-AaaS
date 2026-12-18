# Application lifecycle

The main session coordinates. Start at the current stage. For an existing app, inspect the repository and production evidence already available. Use a capability or operational decision as the unit of work. For small changes record evidence in the existing issue or pull request. Use the capability template for a larger initiative.

| Stage | Lead | Decision and evidence |
|---|---|---|
| Idea and validation | Analyst and owner | Baseline, experiment, success threshold, alternative and investment decision. |
| Requirements and UX | Analyst and architect | Observable user promise, critical journey, accessibility, constraints, abuse and failure cases. |
| UI/UX design system | Designer | Design tokens (light/dark), component inventory, responsive states, accessibility and (for AaaS) approval/timeline flows. |
| Architecture | Architect | Boundary map, options, contract, data model, migration and recovery approach (plus `templates/agent-spec.md` for AaaS). |
| Build | Engineer | Releasable slice, diff and verification results. |
| Independent audit | Reviewer | Findings with evidence and retests. |
| AI evals (AaaS) | Checker and reviewer | Prompt/model eval results, tool precision and 100% safety/guardrail pass from `skills/ai-evals/SKILL.md` (`--profile aaas`). |
| Security test | Reviewer, plus an outside tester before the first customer | Coverage and findings from `skills/security-test/SKILL.md`, for changes to access, sessions, payments, webhooks or tenant data. |
| Correction | Fixer or engineer | One fix log linked to finding IDs. Escalate a design change to architecture. |
| Verify | Checker and reviewer | Rerun affected checks. The reviewer revisits changed judgments. |
| Release decision | Gate and owner | Readiness verdict, exact artifact, remaining risks and authority for rollout. |
| Deploy and operate | Operator | Authorized rollout, real journey result, service objectives, incidents and recovery exercises. |
| Retire | Operator and owner | Consumer migration, retention decisions, revoked authority, shutdown and end of recurring charges. |

## Routing and independence

For a releasable capability, connect the decision record and versioned artifact to the [lifecycle CLI](LIFECYCLE.md). Use its run ID in the issue, release approval and follow-up decision.

Routine presentation changes may use an engineer and deterministic checks. Shared contracts and user-visible behavior need review of affected consumers. Tenant permissions, money, irreversible data changes and continuity-critical services justify a fresh independent reviewer, staging rehearsal and explicit owner decision on residual risk. Select only the roles needed and identify one writer per edited boundary. A change to the design reopens affected implementation and audit evidence.

Run at most one subagent at a time for the main session, including read-only work. The coordinator owns all delegation. Collect the current subagent's handoff and close its session before starting the next. Run interactive browser checks in one browser session at a time. Reuse an existing test session when possible and close any browser sessions this workflow starts when checks finish.

## Handoff and resumption

Reviewers, checkers and gate agents receive read-only permissions. The coordinator or CI runner executes the approved checks and supplies their revision-bound output for independent review. For shared releases, follow ASSURANCE.md to authenticate submission and approval and protect evidence outside the workspace.

Store work under the project’s issue or appcreation/work/<capability>/. Keep brief, findings, fix log, gate verdict and next action together. Pass paths, revision and finding IDs. Never paste secrets or customer data. A fresh coordinator reads the current state and last verified evidence before doing more work. For repeated failures record what changed between attempts. Escalate the specific unanswered question when further iterations add no evidence.

## Model and token policy

models.json controls requested models per role. Claude aliases route architect, reviewer and gate to Opus, implementation, product discovery, UI/UX design and operations to Sonnet, and mechanical work to Haiku. Codex examples use two model families with different effort settings. Choose models enabled in your account before initialization. Model availability, pricing, context limits and effective reasoning effort depend on the host. A high effort selection is a budget choice, not a measured precision score.

Run deterministic checks first. Give each role the smallest relevant evidence packet and a bounded assignment. Record billed usage only when the runtime exposes it. Distinguish tokens from wall time, cost and correctness. Set a task budget and escalation owner in the brief, then compare model choices on representative tasks: accepted findings, defects missed, rework, elapsed time and cost per accepted change. A different model can still reproduce the author’s assumptions. Independence requires fresh review of primary evidence.
