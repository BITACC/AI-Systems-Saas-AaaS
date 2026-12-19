# Operations, Database Sync & Testing Runbook

## 1. Production Deployment (Hostinger VPS)

**Host:** `root@2.25.0.157` (`/opt/spg-business-growth`) · **Public URL:** `https://growth.predictim-globe.com` (Caddy TLS reverse proxy → `growth-web:8790`)

### Docker Compose Services (`deploy/docker-compose.yml`)
| Container | Role | Notes |
|---|---|---|
| `spg-growth-postgres` | PostgreSQL 16 Alpine (`growth_aaas`) | Named volume `growth_pgdata`, `scram-sha-256` auth, `pg_isready` healthcheck, port `5432` |
| `spg-growth-web` | FastAPI + Uvicorn (`:8790`) | Serves Web UI, REST API, `/mcp`, and `/health` |
| `spg-growth-scheduler` | `python -m core.scheduler` | Runs daily GSC/GA4 sync (`07:30`) and weekly Monday SEO audits with per-business error isolation |
| `spg-growth-telegram` | `python -m core.telegram_bot` | 2-way multilingual text & voice Telegram bot |

### Deploy Code Updates to VPS
```powershell
# 1. Run all automated checks locally first (API + RBAC + MCP + Playwright E2E)
python -B "D:\SPG\AI Systems\AppCreation\appcreation.py" check "D:\SPG\AI Systems\Business Growth"

# 2. Commit & push to GitHub
git -C "D:\SPG\AI Systems\Business Growth" push origin main

# 3. Upload code & rebuild containers on VPS
scp -r "D:\SPG\AI Systems\Business Growth\core" "D:\SPG\AI Systems\Business Growth\growth.py" "D:\SPG\AI Systems\Business Growth\requirements.txt" root@2.25.0.157:/opt/spg-business-growth/
ssh root@2.25.0.157 "cd /opt/spg-business-growth && docker compose -f deploy/docker-compose.yml up -d --build && sleep 3 && curl -fsS https://growth.predictim-globe.com/health"
```

---

## 2. Environment Variables (`.env`)

| Variable | Required | Description |
|---|---|---|
| `GROWTH_ADMIN_TOKEN` | **Yes** | Global Super-Admin password (`scope="*"`). |
| `GROWTH_COLLABORATOR_TOKEN` | No | Comma-separated collaborator/org accounts: `pass`, `pass:slug`, or `pass:slug:admin`. |
| `GROWTH_SESSION_SECRET` | Recommended | Secret key for HMAC-SHA256 session cookie signing (defaults to `GROWTH_ADMIN_TOKEN` if unset). |
| `DATABASE_URL` | Recommended | PostgreSQL URL (`postgresql://growth:<pw>@growth-postgres:5432/growth_aaas` on VPS; `@2.25.0.157:5432/growth_aaas` locally). Leave unset to use local SQLite WAL. |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | With Postgres | Credentials for the `growth-postgres` Docker container. |
| `OPENAI_API_KEY` | For AI Chat/TTS | OpenAI API key for Web Chat, TTS, Telegram voice, and Realtime calls. |
| `GROWTH_DAILY_SPEND_CAP_USD` | No (default `10.0`) | Maximum daily AI spend per organization in USD. |
| `GROWTH_PER_RUN_SPEND_CAP_USD` | No (default `1.0`) | Maximum single-run AI spend in USD. |
| `ENABLE_REALTIME_VOICE` | No (`false`) | Set `true` to enable OpenAI Realtime WebRTC voice calls. |
| `GROWTH_MCP_TOKEN` | Optional | Token used by local stdio `python -m core.mcp_server` (defaults to `GROWTH_ADMIN_TOKEN`). |
| `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` / `TELEGRAM_ALLOWED_CHAT_IDS` | Optional | Telegram bot credentials and approved user chat IDs. |

---

## 3. Database Sync & Local SQLite Backups

Because both your local `.env` and VPS `.env` point to the same live PostgreSQL 16 database, **Web, Telegram, Scheduler, MCP, and Local CLI are automatically live-synced**.

To refresh your local SQLite `.db` mirrors from live PostgreSQL at any time (with automatic pre-overwrite backup + `PRAGMA integrity_check`):
```powershell
python growth.py --business spg sync-db --direction pg-to-sqlite
python growth.py --business golden_leopard sync-db --direction pg-to-sqlite
```

Other sync commands:
```powershell
# Create a timestamped online WAL backup of a local .db file
python growth.py --business spg sync-db --direction backup-local

# Push local SQLite tables into PostgreSQL (full dynamic table migration)
python growth.py --business spg sync-db --direction sqlite-to-pg
```

---

## 4. Onboarding a New Organization

### Option A — 1-Click Web UI (Recommended)
1. Sign in as **Super-Admin** on `https://growth.predictim-globe.com/`.
2. Open **System → Organizations**.
3. Fill in `Slug`, `Organization Name`, `Business Model`, `Website`, `Forbidden terms`, `Excluded countries`, and an optional **initial account password** with role **Org Admin** or **Collaborator**.
4. Click **Create Organization** — the server creates `businesses/<slug>/business.yaml`, initializes its `biz_<slug>` PostgreSQL schema, and adds the tenant-locked credential immediately.

### Option B — CLI
```powershell
Copy-Item -Recurse "businesses\_template" "businesses\acme_corp"
# Edit businesses\acme_corp\business.yaml
python growth.py --business acme_corp init
```

---

## 5. Automated Testing & Verification

All automated tests force `DATABASE_URL=""` to run against isolated disposable SQLite databases so they **never touch live production PostgreSQL**:

```powershell
# Run full AppCreation check gate (API + Security + 3-Tier RBAC + MCP + Playwright E2E)
python -B "D:\SPG\AI Systems\AppCreation\appcreation.py" check "D:\SPG\AI Systems\Business Growth"

# Run Playwright E2E alone with visual screenshots saved to a folder
$env:SCREENSHOT_DIR = "D:\temp\pw_shots"
python -B tests/test_ui_playwright.py
```

---

## 6. Troubleshooting & Incident Recovery

- **Check live service health:** `curl -fsS https://growth.predictim-globe.com/health`
- **Inspect container logs:**
  ```bash
  ssh root@2.25.0.157 "docker logs --tail 100 spg-growth-web"
  ssh root@2.25.0.157 "docker logs --tail 100 spg-growth-telegram"
  ssh root@2.25.0.157 "docker logs --tail 100 spg-growth-scheduler"
  ```
- **Verify PostgreSQL directly:**
  ```bash
  ssh root@2.25.0.157 "docker exec spg-growth-postgres pg_isready -U growth -d growth_aaas"
  ```
- **Force re-login for all users (compromised cookie/token):** Rotate `GROWTH_SESSION_SECRET` (or `GROWTH_ADMIN_TOKEN`) in `.env` and restart `spg-growth-web`.
