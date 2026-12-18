---
name: app-testing
description: Design and verify risk-based acceptance evidence.
---

Write an observable success condition for each critical journey. Include denied access, empty data, retries, concurrency and partial failure where the contract requires them. Use representative synthetic inputs and isolate external integrations. Choose unit tests for local decisions, contract tests for boundaries, integration tests for persistence and a browser or client journey for delivery.

Run the supported command against the exact artifact. Capture case IDs, counts, skips, revision, environment and output. A skipped mandatory case leaves the gate open. Compare fresh installation and upgrade from the supported earlier version. Rehearse a failed rollout, verify restored artifact identity and replay the critical journey. Move each confirmed regression into the maintained suite.

For a web application, pair a pytest or equivalent HTTP contract result with a browser journey such as Playwright and a migration rehearsal on the supported database engine. Identify mocked boundaries in each result. Require zero failed or skipped mandatory cases. Establish performance percentiles, workload and permitted regression with the owner before running a load test. Store the raw result and the gate decision together.
