# Protected release setup

Version 2 runs use an explicit local rehearsal or a protected CI policy. Historical version 1 records remain readable. Begin a fresh run to promote a previously prepared release. The booking example explicitly selects rehearsal, which is suitable for disposable environments with synthetic credentials.

## Trust and installation

Deploy the CLI and its Python environment from an administrator-controlled revision or image. Mount the checkout, adapter dependencies and configuration read-only during a protected job. Use a protected CI definition to pin the runner image by digest. Restrict promotion credentials and archive access to that workflow. Run candidate acceptance with disposable credentials. A user with full control of the runner or promotion credentials can bypass a local tool. Never expose signing keys to project hooks.

Install the Python `cryptography` package in the protected verifier image, using your project's dependency lock. Provision two independent Ed25519 keys with separate custodians for submission and review. Restrict the reviewer key to an authenticated approval service or human reviewer. Authorize the submitter key for the submitting team or CI job. Separate key custody enforces organizational independence. Two keys held by one person cannot establish independence.

Set `APPCREATION_POLICY` in protected CI configuration to an administrator-owned JSON file outside the project. Make its archive path a retention-locked store with create/read permission and independently managed protection against replacement and deletion. The following fields are required.

```json
{
  "environment": "staging",
  "runner": "immutable CI runner image digest",
  "submitter_key": "base64 encoding of 32 raw Ed25519 public key bytes",
  "reviewer_key": "base64 encoding of a different raw Ed25519 public key",
  "archive": "/mounted/protected/release-evidence"
}
```

The policy binds one exact target. The CI provider must enforce the specified runner, authenticate operators, enforce archive retention and prevent bypass jobs from using deployment credentials. The CLI records a fingerprint of that policy. Policy or runner changes require fresh acceptance. Protect recovery access and retain the original runner for unfinished rollouts.

## Frozen hooks and signed approval

Use one Python adapter per hook or one adapter with action arguments, for example `["{python}", "ci/release.py", "smoke"]`. List project helper scripts, configuration and resources in the profile's `hook_inputs` array of relative file names. The working directory and `APPCREATION_PROJECT` point to a fresh temporary copy of those inputs on each invocation. The entry script can import frozen helpers and write scratch files. Use `APPCREATION_STATE_DIR` for durable local rehearsal state and `APPCREATION_ARTIFACT` for the frozen candidate. Protected promotions check the Git revision, source and frozen inputs. Recovery uses verified copies with the current compatible Python interpreter, including after an interpreter update. The protected runner administrator owns interpreter compatibility and approval.

Use the protected runner image for external programs, installed packages and the interpreter. Configure runner isolation to prevent hooks reading arbitrary mutable absolute paths or downloading executable code. A Python working directory alone cannot enforce OS-level confinement. Hooks receive `APPCREATION_MODE`. The supplied web adapter accepts only protected mode. Disposable local targets must start with `rehearsal-`; only isolated test credentials belong in those jobs.

1. Run `start` with the protected profile. Inspect the tested artifact, acceptance evidence and scope.
2. Obtain the challenge with `challenge RUN --review CHANGE_ID`. Parse the output JSON. Both signers sign its canonical ASCII JSON bytes using sorted keys, compact separators and no trailing newline. Each checks the run, review reference and release identity before signing.
3. Supply the two base64 signatures in a JSON object with fields `submitter` and `reviewer`. Run `approve RUN --proofs FILE --review CHANGE_ID`. The promotion command verifies the signatures again. Keep private keys in the independent signing systems.
4. On completion, review the exported JSON in the protected archive. Each checkpoint contains the run and full event prefix. `show` verifies local integrity and checks protected checkpoints when the policy is mounted. `archive RUN` retries an interrupted export. An archive write failure after a deployment requires reconciling its recorded state before retrying. Use the same policy for inspection and recovery.
5. Record an explicit `--rationale` when expanding after a missed target. Link the observation window and decision owner.

For generic stack adoption, see the optional FastAPI/PostgreSQL/React adapter under the kit's `examples/web-stack/` directory. Live account permissions, key custody, image pinning and retention need verification in each deployment.

After key rotation, the current policy must still authorize the same environment and point to its original protected archive. Historical inspection and incident recovery validate the recorded policy against the retained checkpoint and reuse the original public keys. New promotions require the current policy.

Rehearsal records show their local assurance level. For independent rehearsal evidence, mount a separately administered retention-locked archive and set `APPCREATION_REHEARSAL_ARCHIVE` before starting. Use `show RUN --require-anchor` to require an exact external checkpoint. The local ledger alone cannot detect someone who rewrites its contents and recomputes every hash.
