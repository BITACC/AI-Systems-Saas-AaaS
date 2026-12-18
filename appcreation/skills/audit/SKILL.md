---
name: app-audit
description: Review a design or implementation and retest findings.
---

# Review a design or implementation and retest findings

1. Select independent evidence for the risks. Check authorization using designated test identities, data isolation, dependency provenance, secrets handling and privacy obligations. Add accessibility, reliability or load checks as warranted.

2. For each finding record scope, evidence, user impact, severity, type, requested correction and retest. Distinguish an observed defect from an unverified risk.

3. Route an exact correction to the fixer. Route business logic or reliability defects to the engineer, contract defects to the architect and ambiguous promises to the owner.

4. Rerun the affected checks and integration boundaries after correction. The final gate identifies accepted risk, owner, expiry and environment still to verify.
