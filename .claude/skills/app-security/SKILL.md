---
name: app-security
description: Establish and verify the security boundary of a release.
---

Identify actors, assets, trust boundaries, privileged jobs and data classifications for the changed journey. Map each boundary to the control owner, expected denial behavior and evidence source. Give the reviewer a role-by-operation matrix covering ordinary users, administrators, tenants and revoked access.

Use synthetic accounts and a disposable target to verify permitted actions, denied access, audit logging and secret redaction using the application's supported interfaces. Review dependency provenance, artifact hashes and CI credential scope. Record the revision, environment, test identity class and observed result. Route defects to the owning component and retest after correction. Require an owner and expiry for unresolved risk before the release decision.

Select applicable OWASP ASVS controls with the security owner and record their version and IDs. Run the project's dependency and secret checks on the release revision, for example pip-audit and Gitleaks where adopted. Record tool versions and triage each actionable finding. A confirmed cross-tenant read or unauthorized write fails the gate. Retest both the permitted and denied paths after correction.
