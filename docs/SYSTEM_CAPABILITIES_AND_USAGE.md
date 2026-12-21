# SPG Multi-Business AI Growth System — Capabilities & Usage Guide

**Version:** `3.0.0` · **Live URL:** `https://growth.predictim-globe.com` · **Root Directory:** `D:\SPG\AI Systems\Business Growth`

This document is the master reference for **what the Growth System can do** and **exact instructions for calling each capability** across Web UI, AI Agents (Antigravity / Claude / Codex), MCP, REST API, Local CLI, and Telegram.

---

## 1. Headlines — What the System Can Do

1. **Multi-Tenant Business Management:** Runs multiple isolated businesses (`golden_leopard`, `spg`, plus 1-click onboarding for new organizations) on one live **PostgreSQL 16** database with isolated schemas (`biz_<slug>`) and local SQLite mirrors.
2. **Technical SEO & AI-Search (GEO):** Live website crawls, Schema.org JSON-LD checks, and impact-prioritized issue tracking.
3. **Google Search Console & GA4 Feedback Loop:** Automated daily API sync (`07:30`), CSV import, and automatic striking-distance quick-win detection (`position 4–15, CTR < 2%`).
4. **Conversion Rate Optimization (CRO):** Structured experiment tracking (hypothesis → variant → baseline/variant CVR → winner).
5. **Content & Editorial Pipeline:** Manages landing pages, technical articles, whitepapers, and case studies from draft to publication.
6. **5-Platform Social & Muse Video 2 Studio:** Plans, scripts, generates (via Higgsfield / Muse Video 2), edits (FFmpeg + safe-zone captions + `-14 LUFS`), QA-checks (18-point gate + Gemini native video review), and logs videos/posts across **YouTube, Facebook, Instagram, TikTok, and LinkedIn** under the **YouTube-First** workflow.
7. **B2B CRM, Multichannel Outreach & Export Operations:** Tracks prospects, interactions across Email/WhatsApp/IG/FB/LinkedIn, FOB/CIF quotes, market intelligence, and **Admin-only** OEM supplier & freight tables.
8. **24/7 AI Assistants & Automation:** Live-context Web AI Chat + TTS + optional Realtime Voice, a **2-way multilingual Telegram Voice & Text Bot**, and a **24/7 Scheduler** (daily GSC/GA4 sync + weekly Monday SEO audits).
9. **Enterprise AaaS Governance & Safety:** 3-Tier RBAC (`Super-Admin`, `Org Admin`, `Collaborator`), Human-in-the-Loop Approval Inbox (SHA-256 payload-bound atomic execution), deterministic server-side guardrails (zero OEM leaks, excluded countries, SPG evidence rules), and atomic daily/per-run USD spend caps.

---

## 2. How to Call Every Capability (6 Entry Points)

### Entry Point A — Web Dashboard (Human UI)
**URL:** `https://growth.predictim-globe.com` (or local `http://127.0.0.1:8790` via `python growth.py --business spg serve`)

- **Sign in** with your role token:
  - **Super-Admin:** `GROWTH_ADMIN_TOKEN` (all organizations, create new orgs, manage API keys & collaborators)
  - **Org Admin:** `<password>:<slug>:admin` (one org, approve/reject proposals, view internal supplier/freight tables)
  - **Collaborator:** `<password>:<slug>` (one org, read & propose only; blocked `403` from internal costs/approvals)
- **Actions available in UI:**
  - Switch between organizations (`golden_leopard`, `spg`, etc.)
  - View 6-pillar KPIs, charts, CRM tables, social calendar, and GSC quick wins
  - Click **Run SEO Audit** or **Sync GSC/GA4**
  - Review and **Approve / Reject** agent proposals in the **Approval Inbox**
  - Chat or speak with the live-context AI Growth Agent
  - Onboard a new organization in 1 click under **System → Organizations**

---

### Entry Point B — AI Agents (Antigravity, Claude, Codex) via Skills
Trigger workflows directly in chat using the installed skill names or trigger phrases:

| Goal | How to Call in Chat | What It Runs |
|---|---|---|
| **Golden Leopard B2B growth, CRM, outreach, social** | Say `"run gl"` or `"gl-growth"` | Loads `golden_leopard.db`, enforces 5-min inbound SLA, zero OEM leaks, YouTube-First rule, and continues prospecting/outreach/content. |
| **SPG / Predictim Globe SEO, GSC, CRO, content** | Say `"run spg"` or `"spg-growth"` | Loads `spg` config + `growth.py --business spg status`, enforces DeepTech guardrails, works on SEO/GEO, GSC, CRO, LinkedIn, ABM. |
| **Predictim Globe multi-product content/CRM** | Say `"run pg"` or `"pg-growth"` | Loads `predictim_globe.db` and `BLOG_GUIDE.md` for prospecting, LinkedIn, and SEO blog posts. |
| **Creative Brief & B2B Script Angles** | Mention `content-brief-skill` or ask for a B2B video brief | Builds a 1-page evidence-backed `brief.md`, hooks, and prompts with Golden Leopard / SPG guardrails. |
| **Plan a Short / Explainer Video** | Mention `video-plan-skill` or *"plan a 25s Arabic Short on..."* | Locks `plan.json` (1.5 s hook, 2.2–2.6 words/sec budget, style key, 3 s CTA, YouTube-First distribution). |
| **Generate Video Clips (Higgsfield / Muse Video 2)** | Mention `scenes-skill` with a locked `plan.json` | Verifies model schema, quotes credits against spend caps, generates **Block 1 pilot first**, then batches after approval. |
| **Assemble, Cut & Caption Video** | Mention `auto-edit-skill` | Runs FFmpeg assembly, `-14 LUFS` loudness, emphasis zooms, music ducking, and mobile safe-zone captions (with Arabic RTL check). |
| **Run 18-Point Video QA & Log to Growth App** | Mention `quality-gate-skill` | Checks duration, loudness, contact sheet, 1.5 s hook strip, zero OEM leaks, native video review (when Gemini available), then logs to `social_posts`. |
| **Deep SEO Audits (Semrush)** | Ask for technical SEO audit, keyword research, SERP analysis, competitor gap, backlink/internal-link/schema audit | Uses installed Semrush skills (`technical-seo-audit`, `keyword-research`, `serp-analysis`, `competitor-gap`, `schema-markup`, etc.). |

---

### Entry Point C — Local CLI (`growth.py`)
Run from `D:\SPG\AI Systems\Business Growth`:

```powershell
# List all configured businesses
python growth.py businesses

# Check live 6-pillar dashboard counts (uses live PostgreSQL via .env)
python growth.py --business golden_leopard status
python growth.py --business spg status

# Technical SEO & GEO
python growth.py --business spg seo                 # List open SEO tasks
python growth.py --business spg audit               # Run live website SEO/Schema/GEO crawl

# Google Search Console & GA4
python growth.py --business spg sync-gsc            # Live API sync (GSC + GA4)
python growth.py --business spg import-gsc Queries.csv --date 2026-12-21
python growth.py --business spg gsc-wins            # Show striking-distance quick wins

# CRO, Content, Social, CRM
python growth.py --business spg cro                 # List CRO experiments
python growth.py --business spg content             # List content pipeline
python growth.py --business golden_leopard social   # List social schedule & posts
python growth.py --business golden_leopard crm      # List top 25 prospects by score

# Database Sync & Backups (PostgreSQL <-> Local SQLite)
python growth.py --business golden_leopard sync-db --direction pg-to-sqlite
python growth.py --business spg sync-db --direction pg-to-sqlite
python growth.py --business spg sync-db --direction backup-local
python growth.py --business spg sync-db --direction sqlite-to-pg

# Run local web server (for local dev/testing)
python growth.py --business spg serve --port 8790
```

---

### Entry Point D — MCP Server (For External Agents & IDEs)
- **Remote Streamable HTTP:** `POST https://growth.predictim-globe.com/mcp` with `Authorization: Bearer <token>`
- **Local Stdio:** `python -m core.mcp_server` (from `D:\SPG\AI Systems\Business Growth`)

| MCP Tool | Purpose |
|---|---|
| `list_businesses` | List organizations accessible to the caller's token scope |
| `get_business_summary` | Get 6-pillar KPI counts (`slug`) |
| `query_table` | Read rows from any allowed table (`slug`, `table`, optional `search`, `limit`) |
| `get_gsc_quick_wins` | Fetch striking-distance GSC queries (`slug`, `limit`) |
| `get_agent_usage` | Check today's USD spend vs. daily cap (`slug`) |
| `list_agent_proposals` | Inspect Approval Inbox items (`slug`, `limit`) |
| `propose_external_action` | Queue a gated action for human approval (`slug`, `tool_name`, `idempotency_key`, `payload`) |
| `approve_agent_proposal` | **Admin-only:** atomically approve & execute a proposal bound to `expected_payload_hash` |
| `report_external_activity` | Idempotently log completed external work (e.g. `source="muse"`, `event_type="social_post_created"`) and auto-route into native tables |
| `list_external_events` | List reported external events (`slug`, `source`, `limit`) |

---

### Entry Point E — REST API (Automation, Scripts & Webhooks)
**Base URL:** `https://growth.predictim-globe.com` · **Auth Header:** `X-Growth-Token: <token>` (or `Authorization: Bearer <token>`)

```bash
# Public health check (no auth required)
curl -sS https://growth.predictim-globe.com/health

# Business summary & analytics
curl -sS -H "X-Growth-Token: $GROWTH_ADMIN_TOKEN" \
  https://growth.predictim-globe.com/api/golden_leopard/summary

curl -sS -H "X-Growth-Token: $GROWTH_ADMIN_TOKEN" \
  https://growth.predictim-globe.com/api/golden_leopard/analytics

# Read any table (social_posts, social_metrics, prospects, interactions, seo_audits, cro_experiments, content_pipeline)
curl -sS -H "X-Growth-Token: $GROWTH_ADMIN_TOKEN" \
  "https://growth.predictim-globe.com/api/golden_leopard/social_posts?limit=100"

# Trigger live SEO audit
curl -sS -X POST -H "X-Growth-Token: $GROWTH_ADMIN_TOKEN" \
  https://growth.predictim-globe.com/api/spg/actions/run-seo-audit

# Sync live GSC & GA4 (Admin only)
curl -sS -X POST -H "X-Growth-Token: $GROWTH_ADMIN_TOKEN" \
  https://growth.predictim-globe.com/api/spg/actions/sync-gsc

# Report a completed Muse video or external action (auto-routes into social_posts)
curl -sS -X POST https://growth.predictim-globe.com/api/golden_leopard/events \
  -H "X-Growth-Token: $GROWTH_ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "source": "muse",
    "event_type": "social_post_created",
    "idempotency_key": "gl-short-ar-2026-12-21-01",
    "title": "Arabic Short — Calcareous Soil Solutions",
    "summary": "QA-passed 25s 9:16 Short ready for YouTube-First upload",
    "auto_route": true
  }'
```

---

### Entry Point F — 24/7 Telegram Bot (Mobile Voice & Text)
Runs continuously in container `spg-growth-telegram`:
- **Send any text or voice note** in any language → transcribed via Whisper → answered with live CRM/SEO/Social context (text + optional TTS voice reply).
- **Switch business context:** `/gl` (Golden Leopard) or `/spg` (SPG / Predictim Globe).
- **Admin access management:** `/approve`, `/revoke`, `/users`.

---

## 3. Quick Reference — "I Want To..."

| What You Want to Do | Fastest Way to Call It |
|---|---|
| Check if the system is alive | `curl -sS https://growth.predictim-globe.com/health` |
| See KPIs & pipeline on mobile | Send a voice note or text on Telegram (`/gl` or `/spg`) or open `https://growth.predictim-globe.com` |
| Run a live SEO/GEO audit | Web UI **Run SEO Audit**, or `python growth.py --business spg audit` |
| Find easy Google ranking wins | `python growth.py --business spg gsc-wins` or MCP `get_gsc_quick_wins` |
| Produce a new Short/Reel end-to-end | Chat: `video-plan-skill` → `scenes-skill` → `auto-edit-skill` → `quality-gate-skill` |
| Log external Muse / agent work | MCP `report_external_activity` or `POST /api/{slug}/events` |
| Sync live cloud DB to local PC | `python growth.py --business <slug> sync-db --direction pg-to-sqlite` |
| Add a brand-new company/business | Web UI → **System → Organizations → Create Organization** |
