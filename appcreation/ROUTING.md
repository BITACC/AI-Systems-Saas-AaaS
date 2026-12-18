# Adaptive token routing

From an initialized project root, let the coordinator run the following command before assigning a recurring task. Pick a stable task class, an honest risk level and a cohort identifier for the evaluation contract. The first selection uses the installed role default.

```powershell
python appcreation/routing.py select . --provider codex --role engineer --task form-validation --risk routine --cohort v1
```

Dispatch the named agent returned in dispatch_agent. For a qualified alternative, select creates a task-specific native agent that preserves the original role instructions and permissions. If the host needs a session reload, or the model is unavailable, use the baseline and record what actually ran. Consult select each time so corrections to the evidence take effect. Existing role files remain usable.

## Collect trustworthy evidence

Record the observed effort for both providers when the native agent specifies it. Use the model picker or host model catalog to confirm each configured ID for the active account. Codex project skills are installed under `.agents/skills/` and Claude skills under `.claude/skills/`. A change to installed skills, bundled skill resources or the native role starts a new evaluation scope.

Choose a few representative, distinct cases with stable acceptance checks and an independent quality signal. Compare candidates on the same inputs, starting state and acceptance contract, preferably using existing evaluation runs. Use a smaller context and focused retests before spending tokens on comparisons. For a mechanical task fully covered by a deterministic check, run the check directly. Initiate additional paid trials only within the task's budget.

After a run, take the total input and output tokens including retries, corrections and attributed review work from the host's usage ledger. Count reasoning or cache tokens only once using the same accounting convention for both routes. If only a session-wide estimate is available, mark usage unavailable in the handoff and skip the observation. Record a pass only when the expected behavior and independent acceptance checks pass. Use the actual model selection and effective effort. For a Claude alias, confirm the resolved version, include it in the cohort definition, and record the confirmed alias; start fresh when that alias changes. Store only opaque case identifiers and aggregate counts in the project-local SQLite ledger. Keep the ledger out of version control.

Example syntax below uses illustrative counts. Substitute the measured values; synthetic runs belong in a separate disposable project.

```powershell
python appcreation/routing.py record . --provider codex --role engineer --task form-validation --risk routine --cohort v1 --case case-01 --model gpt-6.2-sol --effort high --tokens 1400 --outcome pass
python appcreation/routing.py record . --provider codex --role engineer --task form-validation --risk routine --cohort v1 --case case-01 --model gpt-6.2-sol --effort medium --tokens 980 --outcome pass
```

Use a new cohort when the model release, acceptance criteria, host settings or token accounting change. Changes to the native role definition and kit playbooks automatically isolate prior measurements. Record every eligible trial, including unsuccessful ones. If a later audit finds a missed defect, record that original route and case again with outcome fail. Exact duplicates are idempotent and a failure cannot be replaced by a pass in the same cohort.

## Selection rule

A candidate needs five or more distinct cases paired with the current default, at least 20% aggregate token savings and a lower token total on at least 80% of paired cases. Every recorded candidate case in the cohort must pass. If a defect disqualifies the candidate, the next selection returns the best remaining qualifying route or the baseline. Architect, independent reviewer, gate and all consequential assignments retain the default. These thresholds are operating defaults, not statistical guarantees. Compare repeated tasks within a host; token totals do not establish dollar savings across models.

## Existing installations

The kit-level routing.py accepts the path of any project initialized with the earlier native agent layout. To adopt the local invocation above, copy routing.py and ROUTING.md from the kit into the project's appcreation directory and add the routing instruction from START.md to its coordinator guide. Retain project-specific edits. Historical tasks without trustworthy usage cannot establish savings.
