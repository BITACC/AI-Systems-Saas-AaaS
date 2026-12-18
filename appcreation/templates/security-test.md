# Security test

## Agreement
| Item | Value |
|---|---|
| Level | Internal or external |
| Tester and relation to the authors | |
| Revision and artifact digest | |
| Target address and why it is disposable | |
| Written permission, if live or shared | |
| Dates, contact and stop signal | |
| Out of scope | |
| Test accounts: one per role, two organizations | |

For an external tester also agree: qualifications, method (for example OWASP ASVS level 2 and the OWASP Web Security Testing Guide), source code access, confidentiality, deletion of collected data, report format and one included retest.

## Coverage
| Area | Routes or cases | Tested | Result or reason not tested |
|---|---|---|---|
| Public routes | | | |
| Roles | | | |
| Tenants, including the database | | | |
| Sessions and tokens | | | |
| Onboarding, reset and webhooks | | | |
| Production settings | | | |
| Input and files | | | |
| Dependencies, image and secrets | | | |
| Other deployed copies | | | |
| AI agents & prompt injection (if applicable) | | | |

## Findings
| ID | Severity | What an attacker gains | Steps to reproduce | Proven or suspected | Owner | Correction and test | Retested by |
|---|---|---|---|---|---|---|---|

## Decision
Open findings, accepted risk with owner and expiry date, areas not tested, and the date of the next test.
