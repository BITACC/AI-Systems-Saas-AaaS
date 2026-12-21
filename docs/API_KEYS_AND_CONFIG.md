# API Keys, Connectors & Configuration Reference

> **Security Rule:** All actual secret values live **only** in the gitignored `.env` files:
> - **Local PC:** `D:\SPG\AI Systems\Business Growth\.env`
> - **Hostinger VPS:** `/opt/spg-business-growth/.env`
>
> Never commit raw API keys, passwords, or OAuth tokens into git-tracked Markdown or code files. Use `.env.example` as the structural template.

---

## 1. Core Platform, Database & Governance

| Env Variable | Scope | Purpose | Status |
|---|---|---|---|
| `GROWTH_ADMIN_TOKEN` | Global | Super-Admin password (`scope="*"`) for Web UI, REST API, and MCP | Configured |
| `GROWTH_COLLABORATOR_TOKEN` | Per-Org | Comma-separated org accounts (`pass:slug` or `pass:slug:admin`) | Optional |
| `GROWTH_SESSION_SECRET` | Global | HMAC-SHA256 cookie signing secret (defaults to `GROWTH_ADMIN_TOKEN`) | Recommended |
| `DATABASE_URL` | Global | PostgreSQL 16 connection URL (`growth_aaas`); empty = local SQLite WAL | Configured |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | VPS Docker | Credentials for `spg-growth-postgres` | Configured |
| `GROWTH_MCP_TOKEN` | Local MCP | Token for local stdio `python -m core.mcp_server` | Optional |
| `GROWTH_HEALTH_URL` | Scheduler | Health probe URL (default `https://growth.predictim-globe.com/health`) | Defaulted |

---

## 2. AI Models & Spend Controls

| Env Variable | Owner Account | Purpose | Status |
|---|---|---|---|
| `OPENAI_API_KEY` | OpenAI | Web AI Chat, TTS, Telegram Whisper + Voice replies, Realtime Voice | Configured |
| `GEMINI_API_KEY` | `itba.director@gmail.com` (`PredictimGlobe` / `predictimglobe-512412`) | Native `.mp4` video + audio QA (`quality-gate-skill`) and multimodal analysis | **Configured (Local `.env`) — Copy to VPS** |
| `GROWTH_DAILY_SPEND_CAP_USD` | Global | Daily per-organization USD spend cap (default `10.0`) | Defaulted |
| `GROWTH_PER_RUN_SPEND_CAP_USD` | Global | Per-run USD spend cap (default `1.0`) | Defaulted |
| `ENABLE_REALTIME_VOICE` | Global | Enables OpenAI Realtime WebRTC voice (`true`/`false`) | Optional |
| `HIGGSFIELD_KEY_ID` | Higgsfield | Muse Video 2 / Muse Image 2 generation (`scenes-skill`) | Optional |

---

## 3. 24/7 Alerts & Social Media (Observe-Only Analytics)

| Env Variable | Owner Account / Channel | Purpose | Status |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Telegram BotFather | Powers 24/7 Telegram bot + proactive observe-only alerts | Configured |
| `TELEGRAM_CHAT_ID` | Admin Telegram ID | Recipient for 5-min uptime alerts, 10-min IMAP alerts, 08:30 Morning Briefing | Configured |
| `TELEGRAM_ALLOWED_CHAT_IDS` | Team | Approved Telegram collaborators (`chat_id:scope`) | Optional |
| `YOUTUBE_API_KEY` | `golden.leopard.adm` (Google Cloud) | Read-only YouTube Data API v3 stats sync (6-hourly) | **Configured (Local `.env`) — Copy to VPS** |
| `YOUTUBE_CHANNEL_ID_GOLDEN_LEOPARD` | `golden.leopard.adm` | Golden Leopard YouTube Channel ID (`UCFEpNY3y532ojk2phmI0ZDw`) | **Configured (Local `.env`) — Copy to VPS** |
| `YOUTUBE_CHANNEL_ID_SPG` | `itba.director@gmail.com` | Predictim Globe / SPG YouTube Channel ID (`UCcbhxhJnwZKfw7hL1HglyzA`) | **Configured (Local `.env`) — Synced to VPS** |
| `META_PAGE_ACCESS_TOKEN` | Meta Business | Read-only Facebook Page & Instagram Reels insights | Pending |
| `META_IG_USER_ID` | Meta Business | Instagram Business Account ID for Golden Leopard | Pending |
| `LINKEDIN_ACCESS_TOKEN` | LinkedIn Developer App | Read-only LinkedIn Organization analytics | Pending |
| `LINKEDIN_ORG_URN` | LinkedIn Company Page | LinkedIn Organization URN (`urn:li:organization:...`) | Pending |

---

## 4. Email & WhatsApp (Strictly Observe-Only — Zero Auto-Reply)

| Env Variable | Owner Account | Purpose | Status |
|---|---|---|---|
| `SMTP_USER` / `SMTP_PASS` | Hostinger (`contact@goldenleopard.fr`) | Approved outbound SMTP sends + fallback read-only IMAP observer for Golden Leopard | Configured |
| `IMAP_HOST` | Hostinger | IMAP server (default `imap.hostinger.com`, SSL port `993`) | Defaulted |
| `IMAP_USER_GOLDEN_LEOPARD` / `IMAP_PASS_GOLDEN_LEOPARD` | Hostinger (`contact@goldenleopard.fr`) | Optional explicit read-only IMAP override for Golden Leopard | Optional (uses `SMTP_PASS`) |
| `IMAP_USER_SPG` / `IMAP_PASS_SPG` | Hostinger (SPG mailbox) | Read-only IMAP inbox observation for SPG (never sends, never marks read) | Pending |
| `WHATSAPP_PHONE_NUMBER_ID` | Meta WhatsApp Cloud API | Business phone number ID for observe-only inbound webhook | Pending |
| `WHATSAPP_CLOUD_TOKEN` | Meta WhatsApp Cloud API | Cloud API bearer token | Pending |
| `WHATSAPP_VERIFY_TOKEN` | Self-chosen string | Webhook verification token for `GET /webhooks/whatsapp` | Pending |

---

## 5. How to Sync Keys to the Live VPS
Whenever you add or update a key in your local `.env`, add the same line to `/opt/spg-business-growth/.env` on `root@2.25.0.157` and restart the affected containers:

```bash
ssh root@2.25.0.157 "cd /opt/spg-business-growth && docker compose -f deploy/docker-compose.yml up -d growth-web growth-scheduler growth-telegram"
```
