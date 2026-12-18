# From product decision to operational evidence

Use [protected release setup](ASSURANCE.md) for all shared targets. Start from the protected profile template and use the approval challenge with the project's independent signers.

Use the project owner’s decision record and a version-controlled release profile for each capability. Copy `appcreation/templates/release.example.json` into your project as `release.json` and fill in the fields and adapter commands for your application. Run the installed CLI from the project root. Python 3.11+ is sufficient.

```powershell
python appcreation/lifecycle.py . start release.json
python appcreation/lifecycle.py . show RUN_ID
python appcreation/lifecycle.py . challenge RUN_ID --review CHANGE_ID
python appcreation/lifecycle.py . approve RUN_ID --proofs signatures.json --review CHANGE_ID
python appcreation/lifecycle.py . release RUN_ID
python appcreation/lifecycle.py . outcome RUN_ID --value 100 --decision continue --owner "product owner" --reference "measurement window and observation reference"
python appcreation/lifecycle.py . show RUN_ID
```

Replace RUN_ID with the identifier printed before acceptance checks start. For the disposable booking example, use `approve RUN_ID --approver "pilot operator" --review "local rehearsal"`. Use observed measurements for outcome. For customer outcomes, record the population, measurement window, unit, source and limitations in the referenced observation.

## Project and CI integration

1. Link the brief to the investment decision. Record the hypothesis, accountable owner, baseline, target and revisit date. For competing ideas, compare expected user benefit, confidence, dependencies and lifetime cost before allocating the next slice.
2. Set a protected profile's `revision` to the full Git commit checked out by CI. Use a single built file such as a package, archive, or image manifest pinned by digest. Assign each criterion a stable ID, an observable promise and a trusted command that exercises the packaged artifact. Check in the profile and adapters with the source.
3. Run `start` from the exact trusted checkout. It snapshots the profile, artifact and hook inputs, records each attempted criterion’s exit status and stops at the first failure. A new build, revised criterion or changed release procedure needs a new run. Keep the checkout and dependencies pinned across jobs. Bind artifact provenance to the revision in the build pipeline.
4. Have an independent reviewer examine the record and findings. Protected approvals require independent submission and review signatures and a retention-protected archive. Keep the signing identities separate from adapter execution. The local rehearsal label records an operator's test description.
5. Execute `release` in the same project workspace. Jobs must share the ledger, artifact files, trusted checkout and environment lock. Use the deployment platform’s environment lock across machines or different project workspaces. A promotion after candidate preparation requires a fresh run for that target. Hooks execute in a fresh temporary copy of their frozen inputs. Use the state directory for files needed by later hooks. Pass credentials using the CI secret store. Set `hook_timeout_seconds` when the default 300 seconds is unsuitable. The runner terminates the hook's Windows job or POSIX process group on exit. Keep child processes inside that boundary. Adapters that submit work to external services must cancel it or verify it has settled before reporting recovery.
6. Configure `deploy` to capture a known recoverable version and promote the supplied candidate. Configure `smoke` to verify the deployed identity and actual customer journey in the named environment. On either failure, the CLI runs `recover` and `verify_recovery`. A recovered release still exits unsuccessfully so CI cannot promote it. Make recovery idempotent and safe after a partial rollout. For data changes use a rehearsed compatible recovery procedure.
7. If a job dies mid-rollout, inspect the target and use `recover RUN_ID --reference INCIDENT_REF` on the same runner and ledger. Windows closes the hook job when the release process dies. On POSIX, recovery refuses while the recorded process group exists. Stop any surviving group before retrying. Reconcile work already submitted to external systems before recovering. A failed recovery keeps the target blocked for subsequent releases. An interrupted acceptance run has no approval path. Start a fresh run.
8. After the observation window, use `outcome` to record the measured value, result against target, evidence reference and the owner's decision to expand, continue, correct or retire. Link corrective decisions to the next brief. Follow the operations playbook to execute a retirement.

Each adapter receives `APPCREATION_ARTIFACT` (absolute snapshot path), `APPCREATION_SHA256`, `APPCREATION_REVISION`, `APPCREATION_ENVIRONMENT` and `APPCREATION_RUN`. Use the original release identity to locate known-good state during recovery even if the candidate is unavailable. Use exit zero for a passed check or completed operation. Keep detailed logs in the CI job. The ledger contains versioned run records, the frozen profile and timestamped events. `show` exports one record as JSON. Preserve the accompanying artifact and external review and monitoring references according to project retention policy.

## Existing installations

Copy `lifecycle.py`, `assurance.py`, `hook_process.py`, `ASSURANCE.md` and this guide into the existing project's `appcreation/` directory. Add `appcreation/evidence/` to project ignore rules and link this guide from coordinator instructions. Migrate hook commands to standalone project-relative Python adapters. Explicitly label disposable profiles as rehearsals. Complete or reconcile any legacy in-progress rollout with the existing trusted recovery procedure before upgrading. Existing project checks can be invoked from reviewed adapters.
