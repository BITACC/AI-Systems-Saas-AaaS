# 24/7 Observe-Only Activation — Status & TODO Checklist

**Policy (Hard Rule):** The 24/7 scheduler is strictly **OBSERVE, ANALYZE, LOG, and ALERT ONLY**. It **never** sends emails, never auto-replies to buyers/suppliers, never marks mailbox messages as read, and never publishes posts without your explicit review and approval.

---

## Completed Now (Ready to Deploy)

1. **`core/observer.py` (New Observe-Only Engine):**
   - `check_service_health()`: Monitors `growth.predictim-globe.com/health`, every business website (`goldenleopard.fr`, `predictim-globe.com`), and daily AI spend caps (>= 80% warning).
   - `observe_imap_inbox(cfg)`: Strictly read-only Hostinger IMAP watcher (`readonly=True`, `BODY.PEEK[...]`). Never mutates mailbox flags, never sends emails. Deduplicates via SHA-256 in `external_events` (`source='imap-observer'`).
   - `analyze_business_state(cfg)` & `build_daily_briefing()`: Audits overdue `social_posts`, stale `social_metrics` (>7 days), active CRM deals, overdue `next_followup` dates, open High/Critical SEO tasks, pending `agent_proposals`, and top GSC quick wins.
   - `sync_social_analytics(cfg)`: Read-only YouTube Data API v3 puller (auto-activates when `YOUTUBE_API_KEY` + `YOUTUBE_CHANNEL_ID` are set in `.env`) plus Meta/LinkedIn connector status hooks.
2. **`core/scheduler.py` (Upgraded 24/7 Multi-Interval Loop):**
   - **Every 5 min:** Service & website uptime + spend-cap watchdog (Telegram alert only on state changes).
   - **Every 10 min (`08:00–20:00`):** Strictly read-only IMAP inbound email observer (instant Telegram alert on new human emails — zero auto-replies).
   - **Every 6 hours:** Read-only social analytics sync.
   - **Daily `07:30`:** Live GSC/GA4 sync + Monday SEO/GEO crawl.
   - **Daily `08:30`:** Proactive Telegram Morning Briefing across all businesses.
3. **CLI Command (`growth.py`):**
   - Run `python growth.py --business golden_leopard observe` (or `--notify` to push to Telegram, `--check-imap` to run a read-only inbox check).

---

## TODO — Items Requiring Your Credentials or Manual Action

### 1. Deploy Updated Scheduler to Hostinger VPS (Required to Go Live 24/7)

Run from your PC once ready (requires SSH access to `root@2.25.0.157`):

```powershell
scp -r "D:\SPG\AI Systems\Business Growth\core" "D:\SPG\AI Systems\Business Growth\growth.py" root@2.25.0.157:/opt/spg-business-growth/
ssh root@2.25.0.157 "cd /opt/spg-business-growth && docker compose -f deploy/docker-compose.yml up -d --build growth-web growth-scheduler && docker logs --tail 30 spg-growth-scheduler"
```

### 2. Enable 24/7 Read-Only Email Observation per Business (`.env`)

- **Golden Leopard:** Uses existing `SMTP_PASS` with `contact@goldenleopard.fr` automatically (or set `IMAP_USER_GOLDEN_LEOPARD` / `IMAP_PASS_GOLDEN_LEOPARD`).
- **SPG / Predictim Globe:** Add `IMAP_USER_SPG=<spg-email>` and `IMAP_PASS_SPG=<spg-password>` to `.env` if you also want SPG's inbox observed read-only.

### 3. Connect Live Social Media Read-Only APIs (Phase 2)

Add these keys to `.env` (local + VPS `/opt/spg-business-growth/.env`) and restart `spg-growth-scheduler`:

- [x] **YouTube (`golden.leopard.adm`):** Configured in local `.env` (`YOUTUBE_API_KEY` + `YOUTUBE_CHANNEL_ID_GOLDEN_LEOPARD=UCFEpNY3y532ojk2phmI0ZDw`). *(Remember to copy both lines into VPS `/opt/spg-business-growth/.env` during deployment — never commit raw API keys to git.)*
- [ ] **Facebook & Instagram (Meta Graph API):** Add `META_PAGE_ACCESS_TOKEN` and `META_IG_USER_ID` (then wire the Graph API insights query in `sync_social_analytics`).
- [ ] **LinkedIn Organization Analytics:** Add `LINKEDIN_ACCESS_TOKEN` and `LINKEDIN_ORG_URN` (then wire the LinkedIn org stats query in `sync_social_analytics`).
- [ ] **TikTok:** No lightweight public analytics API for small accounts — keep a weekly Chrome Studio check (or local `/schedule` reminder).

### 4. Real-Time Observe-Only WhatsApp Business Webhook (Phase 3)

- [ ] Create a Meta Developer app with **WhatsApp Cloud API** and add `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_CLOUD_TOKEN`, and `WHATSAPP_VERIFY_TOKEN` to `.env`.
- [ ] Add `GET/POST /webhooks/whatsapp` to `core/server.py` to log every inbound WhatsApp message into `external_events` / `interactions` and immediately ping Telegram (strictly observe-only; no auto-reply).
- *(Note: Standard WhatsApp Business mobile app voice calls cannot be captured via API — only Cloud API messages/events.)*

### 5. Optional Creative & QA Upgrades

- [x] **Gemini API Key (`itba.director@gmail.com`):** Configured in local `.env` (`GEMINI_API_KEY`, project `PredictimGlobe` / `predictimglobe-512412`). *(Copy to VPS `/opt/spg-business-growth/.env` during deployment.)*
- [ ] **Higgsfield MCP:** Connect Higgsfield MCP credentials (`HIGGSFIELD_KEY_ID`) so `scenes-skill` can quote and render **Muse Video 2** clips directly.
