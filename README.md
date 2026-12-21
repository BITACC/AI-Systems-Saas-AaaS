# SPG Multi-Business AI Growth AaaS (`growth.predictim-globe.com`)

**Version:** `3.0.0` · **Repository:** `https://github.com/BITACC/AI-Systems-Saas-AaaS` · **Engineering Kit:** `AppCreation (--profile aaas)`

A production-hardened, multi-tenant **Agent-as-a-Service (AaaS)** Growth Operating System that runs multiple isolated businesses from one shared infrastructure — uniting **Web Dashboard**, **AI Voice & Chat Agent**, **Telegram 2-Way Voice Bot**, **24/7 Scheduler**, **REST API**, **MCP Server**, and **Local CLI** on one live **PostgreSQL 16** database (with SQLite WAL fallback and safe local `.db` mirroring).

---

## System Architecture

```mermaid
flowchart LR
    Web["Web Dashboard<br/>(Dark/Light SaaS UI)"] --> API
    TG["Telegram Bot<br/>(2-Way Voice & Text)"] --> DB
    Sched["24/7 Scheduler<br/>(GSC/GA4 + SEO Audit)"] --> DB
    MCP["MCP Clients<br/>(Antigravity / Claude / Cursor)"] -->|POST /mcp| API
    CLI["Local CLI & Prompts<br/>(growth.py)"] --> DB

    subgraph Core["FastAPI + AaaS Runtime (core/)"]
        API["REST API + /mcp + /health<br/>3-Tier RBAC · Signed Cookies"]
        RT["AaaS Runtime<br/>Approval Queue · Guardrails · Spend Caps"]
        API --> RT
    end

    RT --> DB[("PostgreSQL 16<br/>Isolated Schemas: biz_spg, biz_golden_leopard, ...")]
    DB <-->|"sync-db (pg-to-sqlite / sqlite-to-pg)"| Local[("Local SQLite WAL Mirrors<br/>businesses/<slug>/data/*.db")]
```

---

## Core Capabilities

### 6 Growth Pillars
1. **Technical SEO & AI-Search (GEO):** Live crawl audits, Schema.org JSON-LD checks, and impact-prioritized remediation tracking.
2. **Google Search Console & GA4 Feedback Loop:** Live API sync and CSV import with automatic striking-distance quick-win detection (`position 4–15, CTR < 2%`).
3. **Conversion Rate Optimization (CRO):** Structured hypothesis → variant → baseline/variant CVR → winner tracking.
4. **Content & Editorial Pipeline:** Landing pages, technical articles, whitepapers, and case studies.
5. **Multi-Channel Social Calendar:** LinkedIn, YouTube, Instagram, Facebook, and TikTok planning with platform-specific compliance rules.
6. **CRM, ABM & B2B Export Operations:** Prospects, multichannel interactions, proposals/quotes, market intelligence (rendered as formatted Markdown), plus strictly Admin-only OEM supplier and freight tables.

### AaaS Governance & Security (v3.0.0)
- **Human-in-the-Loop Approval Inbox:** External agent writes (`queue_social_post`, `log_outreach_email`, etc.) queue in `agent_proposals` and execute atomically via `BEGIN IMMEDIATE` bound to `payload_hash` and `idempotency_key`.
- **3-Tier RBAC:**
  - **Super-Admin** (`GROWTH_ADMIN_TOKEN`, `scope="*"`): all organizations, create new organizations, manage global API keys.
  - **Org Admin** (`password:slug:admin`): locked to one organization; approves actions in its Approval Inbox and views its internal tables; blocked (`403`) from other organizations and global keys.
  - **Collaborator** (`password:slug` or `password:slug:collaborator`): locked to one organization; read/propose only; zero access to OEM/supplier costs or approvals.
- **Deterministic Guardrails:** Server-side enforcement of `forbidden_public_terms` and `excluded_countries` across chat, proposals, and tool responses.
- **Atomic Spend Caps:** Pre-call `spend_reservations` enforcing per-run and daily per-tenant USD limits across OpenAI Chat and TTS.
- **MCP Server (`POST /mcp` + stdio):** 8 RBAC-enforced MCP tools for Antigravity, Claude Desktop, and Cursor.

---

## Documentation Index

| Document | Contents |
|---|---|
| **[System Capabilities & Usage Guide](docs/SYSTEM_CAPABILITIES_AND_USAGE.md)** | Complete headline inventory of what the system can do and how to call every capability (Web UI, AI Skills, CLI, MCP, REST API, Telegram) |
| **[24/7 Observe-Only Activation & TODO](docs/TODO_24_7_ACTIVATION.md)** | What is built for 24/7 observe-only monitoring (health, read-only IMAP, Telegram briefings) and remaining API keys/VPS deployment TODOs |
| **[API Keys & Configuration Reference](docs/API_KEYS_AND_CONFIG.md)** | Full inventory of all `.env` keys, owner accounts (`golden.leopard.adm`, `itba.director@gmail.com`, Hostinger, Meta, LinkedIn), and VPS sync steps |
| **[Architecture & Data Model](docs/ARCHITECTURE.md)** | Multi-tenant isolation, 3-tier RBAC, HMAC session signing, AaaS approval state machine, spend caps, 13-table schema, and frontend architecture |
| **[REST API & MCP Reference](docs/API_AND_MCP.md)** | Complete HTTP endpoint reference, authentication, MCP Streamable HTTP & stdio setup, and all 8 MCP tool schemas |
| **[Operations, Sync & Testing](docs/OPERATIONS.md)** | VPS Docker Compose setup, PostgreSQL ↔ SQLite sync commands, `.env` reference, organization onboarding, Playwright E2E, and incident recovery |
| **[AppCreation AaaS Guide](appcreation/AAAS.md)** | Engineering lifecycle, bounded autonomy standards, AI eval gates, and release assurance |

---

## Quick Start

```powershell
cd "D:\SPG\AI Systems\Business Growth"
pip install -r requirements.txt

# Check live status (uses DATABASE_URL from .env -> live PostgreSQL, or local SQLite if unset)
python growth.py --business spg status
python growth.py --business golden_leopard status

# Mirror live PostgreSQL back into local SQLite .db files anytime
python growth.py --business spg sync-db --direction pg-to-sqlite
python growth.py --business golden_leopard sync-db --direction pg-to-sqlite

# Run local web server
python growth.py --business spg serve --port 8790

# Run full automated verification suite (API + RBAC + MCP + Playwright E2E)
python -B "D:\SPG\AI Systems\AppCreation\appcreation.py" check "D:\SPG\AI Systems\Business Growth"
```
