# AI Business Growth Platform (Multi-Business Operating System)

**Location:** `D:\SPG\AI Systems\Business Growth`

A comprehensive, model-agnostic, multi-tenant AI Growth Engine designed to run **any business** from one shared infrastructure while keeping each business's **database, audience, tone, active modules, and confidentiality guardrails 100% isolated**.

---

## Core Architecture (6 Growth Pillars)

1. **Technical SEO & AI-Search (GEO):** Integrates with `D:\SPG\Website\claude-seo`, tracks Core Web Vitals, Schema.org JSON-LD, internal linking, and AI-search citability.
2. **Search Console & GA4 Feedback Loop:** Imports Google Search Console exports, detects low-CTR quick wins (`position 4–15, high impressions, CTR < 2%`), and tracks ranking deltas.
3. **Conversion Rate Optimization (CRO):** Structured hypothesis → experiment → baseline CVR → variant CVR → winner tracking across landing pages, interactive demos, CTAs, and forms.
4. **Website Content & Editorial Pipeline:** Manages landing pages, technical articles, whitepapers, case studies, and SEO refresh cycles.
5. **Multi-Channel Social Media Engine:** Plans and tracks LinkedIn, YouTube, Instagram, Facebook, and TikTok posts with platform-specific rules.
6. **CRM, ABM / B2B Outreach & Proposals:** Supports both **high-touch DeepTech Consultancy ABM** (RFPs, discovery calls, proposals) and **B2B Physical Product Export** (importers, FOB/CIF quotes, freight rates, strictly Admin-only OEM/supplier tables).

---

## Business Isolation (`businesses/<slug>/business.yaml`)

Each business declares its own `business_model`, `audience`, `tone`, `active_modules`, and hard `guardrails` (forbidden terms, excluded countries, confidentiality rules):

| Business Slug | Business Model | Audience & Positioning |
|---|---|---|
| `spg` | `deeptech_consultancy_software` | Enterprise CTOs, VPs of Operations/Supply Chain, Port/Maritime & Industrial Engineering leaders (Evidence-led conversion, thought leadership, ABM, SEO/GEO, CRO) |
| `golden_leopard` | `b2b_physical_export` | Specialty fertilizer importers & distributors across MENA, Africa, Asia & Central Asia (Zero OEM leaks, zero Israel, FOB/CIF quotes, multilingual Reels) |
| `_template` | *Any new business* | Copy `_template/` → edit `business.yaml` → run `python growth.py --business <slug> init` |

---

## Quick Start (CLI & Web Dashboard)

```powershell
cd "D:\SPG\AI Systems\Business Growth"
pip install -r requirements.txt

# Check SPG status across all 6 growth pillars
python growth.py --business spg status

# List SEO/GEO tasks, GSC low-CTR quick wins, CRO experiments, or content pipeline
python growth.py --business spg seo
python growth.py --business spg gsc-wins
python growth.py --business spg cro
python growth.py --business spg content

# Import a Google Search Console CSV export (Queries.csv / Pages.csv)
python growth.py --business spg import-gsc "D:\SPG\Website\https___www.predictim-globe.com_-Performance-on-Search-2026-07-14\Queries.csv"

# Launch the multi-business web dashboard (Admin + Collaborator roles)
python growth.py --business spg serve --port 8790
```

## Cloud / Global Collaborator Deployment
- Deploy anywhere (Hostinger VPS, Railway, Render) using the included `Dockerfile`.
- Role-based access control (`ADMIN_TOKEN` vs `COLLABORATOR_TOKEN` in `.env`) guarantees collaborators only see approved commercial/content/SEO data — never Admin-only supplier costs or internal margins.
