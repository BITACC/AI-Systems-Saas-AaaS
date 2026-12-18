---
name: app-observability
description: Exercise production signals, incident response and outcome review.
---

Choose a critical user action and define its success indicator, latency boundary, measurement window, owner and service objective. Instrument requests, queues and dependencies with a common request identifier. Review sampling, sensitive fields and cardinality before enabling telemetry.

In staging, exercise a successful journey and a controlled failure. Verify the dashboard shows both, the intended owner receives the alert and the runbook identifies a concrete recovery action. Measure detection and restoration time. Confirm recovery through the user journey and service signals. At the agreed review date compare task completion, incident volume, operating cost and support demand against the original baseline. Assign corrective work and a review date.

For a request-based service, record successful requests divided by eligible requests and p95 latency over the team's agreed window. With OpenTelemetry or the project equivalent, follow one trace from request to dependency and correlate its error with the alert. Define minimum traffic, stop threshold and recovery budget before rollout. Halt when that threshold is crossed. Verify the service returns inside budget over the agreed recovery window before resuming.

For an Agent-as-a-Service (AaaS) workload, also capture a per-run agent trace (prompt version, tenant ID, tools invoked, guardrail blocks, latency and token or voice cost), enforce per-tenant spend caps with alerting before exhaustion, and track the human-override rate (proposals edited or rejected by operators) alongside task completion.
