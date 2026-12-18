---
name: app-security-test
description: Attack a disposable copy of the application to find access and abuse defects, or prepare and follow up an external penetration test.
---

# Test the application as an attacker would

`app-security` sets the boundaries and controls. This procedure tries to break them. It supports two levels, and a report must say which one it is:

- **Internal test:** a fresh reviewer who did not write the code. Run it before every release that changes access, sessions, payments, webhooks or tenant data.
- **External test:** a qualified tester from outside the organization. Arrange it before the first real customer, after a major change, and at least yearly. An internal or AI-run test never replaces it.

Fill in `appcreation/templates/security-test.md` first. Test only a disposable copy with synthetic accounts and data. Testing a live or shared system needs the owner's written permission with the target, dates and contact. Stop and report at once if real data becomes visible.

## What to test

1. **Every route.** Generate the list from the running application, not from documentation. Mark each route public, signed-in or permission-checked. Every public route and every signed-in route without a permission check needs a stated reason.
2. **Roles.** Call each changing action as every role, including read-only, and as a signed-out visitor. Check that a lower role cannot change, reset or delete a higher one.
3. **Tenants.** With two organizations, try to read, change, restore and delete the other's records by ID, by name and through exports, caches and files. Test the database's own isolation with the application's database account.
4. **Sessions and tokens.** Test expiry, sign-out, password change, password reset, role change, deactivation and multi-factor steps. An old session must stop working after each of them. Check the lifetime and scope of machine tokens.
5. **Entry points without a sign-in.** Cover registration, password reset, purchase or onboarding pages, webhooks and health pages. Confirm that the sender is verified, that names or emails supplied by a visitor never select an existing account, and that repeated calls are limited.
6. **Production settings.** Search for test, demo, mock and debug paths, then prove each one is off with the production configuration.
7. **Input.** Cover injection, file uploads, spreadsheet formulas in exports, path traversal, oversized requests and links the server fetches.
8. **Supply chain and secrets.** Scan dependencies, the image and the Git history. Record tool versions.
9. **Deployed copies.** List every address where any version still runs, including abandoned hosts. An old copy keeps its old defects.
10. **Autonomous agents and AI surfaces (when `--profile aaas` or AI tools are present).** Test indirect prompt injection from untrusted inputs (scraped web pages, inbound emails, uploaded files), tool-call privilege escalation (lower-role chat attempting admin tools or admin tables), cross-tenant memory or RAG leakage, output guardrail bypasses across both text and voice/realtime channels, and spend-cap abuse via repeated or looping calls.

## Report and correction

For each finding give the affected revision, steps to reproduce on the disposable copy, what an attacker gains, severity and owner. Separate what was proven from what is suspected. Keep secrets and customer data out of the report.

Correct critical and high findings before release. Each correction needs a test that fails on the old code and passes on the new one. A person other than the one who made the correction retests it. An external tester retests their own findings.

List what was not tested. Finding nothing is a result only when the coverage is recorded.
