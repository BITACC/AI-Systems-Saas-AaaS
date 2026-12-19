# REST API & MCP Server Reference

**Base URL:** `https://growth.predictim-globe.com`

## Authentication

Supply credentials via any of:
- **Bearer header (recommended for MCP & API clients):** `Authorization: Bearer <token>` *(supported on `/mcp`)*
- **API header:** `X-Growth-Token: <token>`
- **Browser session cookie:** `growth_session` (set automatically by `POST /login`)

Token formats:
- **Super-Admin:** `GROWTH_ADMIN_TOKEN`
- **Org Admin:** `<password>:<slug>:admin` (configured in `GROWTH_COLLABORATOR_TOKEN`)
- **Org Collaborator:** `<password>:<slug>` or `<password>:<slug>:collaborator`

---

## REST API Endpoints

### Health & Auth
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | Public | Readiness check: verifies all organization DBs (`SELECT 1`), reports `version`, `backend` (`postgresql` or `sqlite`), and `businesses` count. |
| `POST` | `/login` | Public (form) | Validates `password`, sets HMAC-signed `growth_session` cookie, redirects safely to `next_url` (or `/?business=<scope>` for tenant-locked accounts). |
| `GET` | `/logout` | Public | Clears `growth_session` cookie and redirects to `/`. |

### Organizations & Admin (Global Super-Admin Only)
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/businesses` | Any authenticated | Lists organizations visible to the caller's `scope`. |
| `POST` | `/api/admin/organizations` | Super-Admin (`scope="*"`) | Creates a new organization (`business.yaml` + DB/schema init) and optionally issues an initial `admin` (Org Admin) or `collaborator` password. |
| `GET` | `/api/admin/connectors` | Any authenticated | Returns boolean connector status; includes masked collaborator/Telegram lists for Super-Admin only. |
| `POST` | `/api/admin/keys` | Super-Admin (`scope="*"`) | Atomically saves allowed integration keys or appends collaborator tokens to `.env`. |
| `POST` | `/api/admin/collaborators/remove` | Super-Admin (`scope="*"`) | Removes a web or Telegram collaborator by index. |

### Business Data & Growth Actions (Tenant-Scoped)
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/{slug}/summary` | Tenant member | 6-pillar KPI counts, `open_seo_tasks`, `active_cro_experiments`, `pending_approvals`. |
| `GET` | `/api/{slug}/analytics` | Tenant member | Breakdown charts (`prospects_by_stage`, `prospects_by_country`, `interactions_by_channel`, `social_by_status`). |
| `GET` | `/api/{slug}/gsc/quick-wins` | Tenant member | Striking-distance GSC queries (`position 4–15, CTR < 2%`). |
| `GET` | `/api/{slug}/{table}?limit=1000` | Tenant member* | Reads rows from an allowed table. *Admin-only tables (`suppliers_internal`, `freight_rates`, `suppliers`, `supplier_quotes`) return `403` for collaborators.* |
| `POST` | `/api/{slug}/seo_audits` | Tenant member | Adds an SEO/GEO task. |
| `POST` | `/api/{slug}/cro_experiments` | Tenant member | Adds a CRO experiment. |
| `POST` | `/api/{slug}/content_pipeline` | Tenant member | Adds a content item. |
| `PATCH` | `/api/{slug}/{table}/{row_id}` | Tenant member | Updates `status` on `seo_audits`, `cro_experiments`, `content_pipeline`, or `social_posts`. |
| `POST` | `/api/{slug}/actions/run-seo-audit` | Tenant member | Runs a live SEO/GEO crawl on the organization's website. |
| `POST` | `/api/{slug}/actions/sync-gsc` | Org Admin / Super-Admin | Syncs live Google Search Console & GA4 metrics via API. |

### AaaS Approval Queue & Spend Metering
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/{slug}/agent/usage` | Tenant member | Returns today's `spent_usd`, `daily_cap_usd`, `remaining_usd`, `tokens`, and `calls`. |
| `GET` | `/api/{slug}/agent/proposals` | Tenant member | Lists Approval Inbox proposals (`proposed`, `executing`, `executed`, `uncertain`, `rejected`). |
| `POST` | `/api/{slug}/agent/proposals` | Tenant member | Proposes a gated external action (`tool_name`, `summary`, `payload`, `idempotency_key`). Guardrails enforced server-side. |
| `POST` | `/api/{slug}/agent/proposals/{id}/approve` | Org Admin / Super-Admin | Atomically approves and executes a proposal bound to `{"expected_payload_hash": "<sha256>"}`. |
| `POST` | `/api/{slug}/agent/proposals/{id}/reject` | Org Admin / Super-Admin | Rejects a pending proposal with `{"reason": "..."}`. |

### AI Chat, TTS & Realtime Voice
| Method | Path | Auth | Description |
|---|---|---|---|
| `POST` | `/api/{slug}/chat` | Tenant member | Live-context AI Growth Agent chat with spend reservation and output guardrails (`guardrail_blocked: true` if blocked). |
| `POST` | `/api/{slug}/tts` | Tenant member | Converts agent reply to `audio/mpeg` (`gpt-4o-mini-tts`) with spend reservation. |
| `POST` | `/api/{slug}/realtime-session` | Tenant member | Issues ephemeral OpenAI Realtime WebRTC token when `ENABLE_REALTIME_VOICE=true`. |

---

## MCP Server (Model Context Protocol)

**Protocol:** JSON-RPC 2.0 (`2025-03-26`) · **Server:** `spg-growth-aaas` v3.0.0

### 1. Remote Streamable HTTP (`POST /mcp`)
Add to Antigravity, Claude Desktop, or Cursor MCP configuration:

```json
{
  "mcpServers": {
    "spg-growth-aaas": {
      "url": "https://growth.predictim-globe.com/mcp",
      "headers": {
        "Authorization": "Bearer <your-admin-or-org-token>"
      }
    }
  }
}
```

### 2. Local Stdio (`python -m core.mcp_server`)
```json
{
  "mcpServers": {
    "spg-growth-aaas-local": {
      "command": "python",
      "args": ["-m", "core.mcp_server"],
      "cwd": "D:\\SPG\\AI Systems\\Business Growth"
    }
  }
}
```
Uses `GROWTH_MCP_TOKEN` (or falls back to `GROWTH_ADMIN_TOKEN`) and `DATABASE_URL` from `.env`.

### Exposed MCP Tools (8)

| Tool | Required Args | RBAC & Safety Behavior |
|---|---|---|
| `list_businesses` | *(none)* | Filtered strictly to caller's `scope`. |
| `get_business_summary` | `slug` | Enforces tenant scope; hides admin-only counts from collaborators. |
| `query_table` | `slug`, `table` *(opt: `search`, `limit`)* | Enforces tenant scope; blocks `suppliers_internal`, `freight_rates`, `suppliers`, `supplier_quotes` for collaborators. |
| `get_gsc_quick_wins` | `slug` *(opt: `limit`)* | Enforces tenant scope. |
| `get_agent_usage` | `slug` | Returns daily spend vs. cap telemetry. |
| `list_agent_proposals` | `slug` *(opt: `limit`)* | Lists Approval Inbox rows for `slug`. |
| `propose_external_action` | `slug`, `tool_name`, `idempotency_key`, `payload` *(opt: `summary`)* | Enforces guardrails and queues in `proposed` state (never bypasses human approval). |
| `approve_agent_proposal` | `slug`, `proposal_id`, `expected_payload_hash` | **Admin-only** (`org_admin` for own org or `Super-Admin`); verifies exact `payload_hash` before atomic execution. |

### Quick `curl` Smoke Test
```bash
curl -sS -X POST https://growth.predictim-globe.com/mcp \
  -H "Authorization: Bearer $GROWTH_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```
