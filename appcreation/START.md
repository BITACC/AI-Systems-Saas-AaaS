# Start an application capability

Read project.md and PROCESS.md (and AAAS.md when initialized with `--profile aaas`). Inspect the project's existing instructions and the work item. For a new capability, copy templates/capability.md into the existing issue or work/<capability>/brief.md; for an autonomous AI agent capability, also copy templates/agent-spec.md. Fill only decisions that matter to the current stage.

Give the main session this coordinator assignment:

> Coordinate AppCreation for [capability] in [project]. Start at [stage]. The user is [actor], the expected outcome is [observable result], and the authorized scope is [design, implementation, review or release]. Inspect project evidence. Choose the appropriate roles and skills, delegate when the host permits, and use the model mapping where supported. Require independent evidence for consequential decisions. Keep handoffs in the work record and finish with actual results, unresolved risks and next owner.

To request one specialist: “Use app-architect to review the design for [capability]. Read the brief and application architecture skill, compare alternatives, record the decision and return its evidence path.” To resume: “Read the last handoff, verify the revision, and continue the first unresolved item within scope.”

Use at most one native subagent at a time. Close it before starting another. If delegation is unavailable, the main session can apply the role prompts sequentially and record this as single-session review. Run repository checks separately. The coordinator cannot claim a model invocation, external approval, deployment or passed gate without evidence.

## Release and follow up

For a release, use [the lifecycle CLI](LIFECYCLE.md) with the project's trusted release profile. Carry the run ID through independent review, rollout, recovery and the product owner's outcome review.

## Choose a model using project evidence

For recurring task classes, follow [adaptive token routing](ROUTING.md). Before delegation run the selector and dispatch the returned agent. Use only observed, attributable usage and acceptance results to update the ledger after the work. Record missed defects, rerun selection on the next assignment, and start a fresh cohort when the evaluation contract changes. Use deterministic tools directly for fully mechanical checks.
