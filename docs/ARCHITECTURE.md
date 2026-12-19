# Architecture & Security Design

## 1. Multi-Tenant Isolation Model

Every organization ("business") is defined by an isolated directory under `businesses/<slug>/business.yaml` with:
- `business_model` (`deeptech_consultancy_software`, `b2b_physical_export`, `saas_product`, `agency`)
- `active_modules` (controls active workflows and scheduler jobs)
- `guardrails` (`forbidden_public_terms`, `excluded_countries`)

### Storage Isolation (Dual Engine — `core/db.py`)
- **Production (PostgreSQL 16 — Bridge Model):** When `DATABASE_URL` starts with `postgresql://`, `get_conn(cfg)` routes every query to a dedicated schema `biz_<slug>` (`SET search_path TO "biz_<slug>", public`). A `_PgConnProxy` + `_HybridRow` layer provides transparent compatibility with both `row['column']` and `row[0]` access, `SAVEPOINT`-safe optional table probing, and `SERIAL PRIMARY KEY` / `%s` translation.
- **Local / Test Fallback (SQLite WAL — Silo Model):** When `DATABASE_URL` is unset, each organization uses its own isolated SQLite file (`businesses/<slug>/data/<slug>.db` or `growth.db`) with `PRAGMA journal_mode=WAL;`, `PRAGMA busy_timeout=10000;`, and `PRAGMA foreign_keys=ON;`.

---

## 2. Authentication & 3-Tier RBAC (`core/server.py`)

### Session & Token Security
- **Fail-Closed Default:** If neither `GROWTH_ADMIN_TOKEN` nor `GROWTH_COLLABORATOR_TOKEN` is configured, all protected routes return `503 Service Unavailable` (unless `GROWTH_ALLOW_UNAUTHENTICATED=true` is explicitly set for local dev).
- **Constant-Time Verification:** All token and HMAC signature checks use `hmac.compare_digest`.
- **Signed Session Cookies:** `POST /login` sets an `HttpOnly`, `SameSite=Lax` (and `Secure` over HTTPS / `X-Forwarded-Proto: https`) cookie formatted as:
  ```text
  <role>:<scope>:<expiry_unix>:<hmac_sha256_hex>
  ```
  Raw passwords are **never** stored in cookies. Rotating `GROWTH_SESSION_SECRET` or `GROWTH_ADMIN_TOKEN` immediately invalidates existing sessions.
- **Input & Redirect Hardening:**
  - `next_url` is validated to allow only local relative paths (`/` without `//`, `\`, or CRLF) to prevent open redirects.
  - `slug` is strictly validated against `^[a-z0-9][a-z0-9_-]{0,63}$` and resolved inside `BUSINESSES_DIR` to prevent path traversal.
  - `.env` updates reject `\r`, `\n`, and `\0` and write atomically via temp file + `os.replace`.

### 3-Tier Role Matrix

| Capability | Global Super-Admin (`GROWTH_ADMIN_TOKEN`, `scope="*"`) | Org Admin (`pass:slug:admin`) | Collaborator (`pass:slug` or `pass`) |
|---|---|---|---|
| Switch across all organizations | Yes | No (locked to `slug`) | Locked if `:slug` set |
| Create new organizations (`POST /api/admin/organizations`) | Yes | `403 Forbidden` | `403 Forbidden` |
| View/edit global `.env` API keys & tokens | Yes | `403 Forbidden` | `403 Forbidden` |
| Approve / reject Approval Inbox proposals | Yes | Yes (own org only) | `403 Forbidden` |
| Read Admin-only OEM/supplier/freight tables | Yes | Yes (own org only) | `403 Forbidden` |
| Sync GSC/GA4 API | Yes | Yes (own org only) | `403 Forbidden` |
| Read CRM, SEO, CRO, Content, Social, Market Intel | Yes | Yes (own org only) | Yes (within scope) |
| Propose external actions & use AI Chat/Voice | Yes | Yes (own org only) | Yes (guardrail-filtered) |

---

## 3. AaaS Runtime Controls (`core/aaas_runtime.py`)

### Human-in-the-Loop Approval State Machine
External side effects (outbound emails, scheduled social posts, quotes) never execute blindly:
1. **Propose (`proposed`):** `propose_action()` canonicalizes the JSON payload, enforces `assert_guardrails()`, computes `SHA-256(payload_json)`, and inserts an idempotent row into `agent_proposals` keyed by `UNIQUE(tenant_id, idempotency_key)`.
2. **Atomic Claim (`proposed -> executing`):** `approve_and_execute()` verifies `ctx.role in APPROVER_ROLES` and runs an atomic `BEGIN IMMEDIATE` update requiring exact `tenant_id`, `status = 'proposed'`, and `expected_payload_hash`.
3. **Execute & Complete (`executing -> executed`):** Runs the tool executor with `idempotency_key`, runs `assert_guardrails()` on the outbound result, and records `status = 'executed'`.
4. **Failure Recovery (`executing -> uncertain`):** If the external call fails or drops mid-dispatch, the row transitions to `uncertain` and raises `ReconciliationRequired` on blind retry until reconciled.

### Atomic AI Spend Reservations
Before billable OpenAI Chat (`/api/{slug}/chat`) or TTS (`/api/{slug}/tts`) calls:
1. `reserve_spend()` runs inside `BEGIN IMMEDIATE`, summing `reserved` + `settled` costs for `(tenant_id, day_utc)` and `(tenant_id, run_id)` against `GROWTH_DAILY_SPEND_CAP_USD` and `GROWTH_PER_RUN_SPEND_CAP_USD`. Exceeding either raises `BudgetExceeded` (`HTTP 429`).
2. On success, `reconcile_spend()` settles actual tokens and cost (rejecting any settlement above the reserved max).
3. On upstream error/timeout, `release_reservation()` releases the unused budget.

---

## 4. Database Schema (13 Unified Tables)

Every organization schema (`biz_<slug>`) contains:
1. `seo_audits` — Technical SEO, GEO/AI-Search, Schema, CWV issues & verification status
2. `gsc_metrics` — Google Search Console query & page snapshots (`clicks`, `impressions`, `ctr`, `position`)
3. `cro_experiments` — Hypotheses, variants, baseline/variant metrics, and winners
4. `content_pipeline` — Editorial calendar, target keywords, intent, and status
5. `social_posts` — Multi-platform social calendar & performance metrics
6. `prospects` — ABM enterprise accounts or B2B importers (`tier`, `score`, `stage`)
7. `interactions` — Multichannel outreach log (Email, LinkedIn, Call, Demo, DM)
8. `proposals_quotes` — Consulting RFPs/proposals or FOB/CIF export quotes
9. `market_intel` — Competitor, tender, regulation, and regional demand briefs (Markdown)
10. `suppliers_internal` — *(Admin-only)* Internal OEM/supplier costs & terms
11. `freight_rates` — *(Admin-only)* Origin/destination port container rates
12. `agent_proposals` — Durable AaaS Approval Inbox (`idempotency_key`, `payload_hash`, `status`)
13. `spend_reservations` — Per-tenant, per-run AI cost reservations & settled token ledger

Legacy Golden Leopard tables (`quotes`, `suppliers`, `supplier_quotes`, `social_metrics`, `fertilizer_price_checks`, `fertilizer_price_history`, `new_product_opportunities`, `sourcing_platforms`, `supplier_quote_sources`) are preserved intact in `biz_golden_leopard` and seamlessly surfaced via API fallbacks.

---

## 5. Frontend Architecture (`core/ui_template.py`)

- **Executive SaaS Theme:** Dark and Light modes persisted in `localStorage`, Inter + JetBrains Mono typography, hairline borders, and inline Lucide-style SVG icons.
- **Responsive Navigation:** Sticky desktop sidebar + mobile slide-in drawer (`<900px`) with zero horizontal overflow (verified at `1440×900` and `390×844` via Playwright).
- **Rich Record Details Modal:** Automatically renders Markdown (`#`, `##`, `###`, `**bold**`, `*italic*`, `` `code` ``, bullet and numbered lists) safely (HTML-escaped first) for long fields such as `summary`, `body`, `notes`, `copy`, and `recommendation`.
- **AI Growth Agent Drawer:** Slide-over panel supporting text chat, quick-prompt chips, Web Speech voice input, and OpenAI TTS spoken replies.
