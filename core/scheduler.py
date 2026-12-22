"""
24/7 Multi-Business Automated Growth Scheduler (for Hostinger VPS / Docker / local daemon).
Runs strictly OBSERVE-ONLY monitoring, analytics sync, and proactive Telegram briefings
with per-business error isolation.

HARD SAFETY RULE:
- NEVER sends emails or auto-replies to clients/suppliers without explicit human review.
- NEVER publishes social posts automatically without approval.

Cadence:
- Every 5 min:  Service & website uptime + daily spend cap watchdog (alerts Telegram on state changes)
- Every 10 min: Read-only Hostinger IMAP inbox observer during active hours 08:00-20:00 (instant Telegram alert on new human emails)
- Every 6 hrs:  Read-only social analytics sync (YouTube/Meta/LinkedIn when configured in .env)
- Daily 07:30:  GSC/GA4 live API sync + Monday live SEO/GEO website crawl
- Daily 08:30:  Proactive Telegram Morning Briefing across all configured businesses

Run: python -m core.scheduler
"""
from __future__ import annotations

import datetime
import logging
import time
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

from .audit_runner import run_live_seo_audit
from .config import list_businesses, load_business
from .db import append_handoff, init_db
from .gsc_ga4_sync import sync_ga4_api, sync_gsc_api
from .observer import (
    build_daily_briefing,
    check_service_health,
    observe_imap_inbox,
    send_telegram_alert,
    sync_social_analytics,
)
from .strategist import run_weekly_strategy_review

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [growth-scheduler] %(message)s",
)
log = logging.getLogger("growth.scheduler")

_LAST_DOWN_SET: set[str] = set()
_LAST_SPEND_ALERT_DAY: dict[str, datetime.date] = {}


def run_daily_cycle() -> None:
    today = datetime.date.today()
    for slug in list_businesses():
        try:
            cfg = load_business(slug)
            init_db(cfg)
            log.info("Running daily cycle for business=%s date=%s", slug, today)
            if "search_console_ga4" in cfg.active_modules:
                gsc_status = sync_gsc_api(cfg).get("status")
                ga4_status = sync_ga4_api(cfg).get("status")
                log.info("business=%s gsc=%s ga4=%s", slug, gsc_status, ga4_status)
            if today.weekday() == 0 and "seo_geo" in cfg.active_modules:
                new_issues = run_live_seo_audit(cfg).get("new_issues_logged", 0)
                log.info("business=%s seo_audit new_issues=%s", slug, new_issues)
                append_handoff(cfg, f"Scheduled weekly SEO/GEO audit logged {new_issues} new issues.")
        except Exception:
            log.exception("Daily cycle failed for business=%s (continuing other businesses)", slug)


def run_health_check() -> None:
    global _LAST_DOWN_SET
    health = check_service_health()
    current_down = set(health.get("down") or [])
    newly_down = current_down - _LAST_DOWN_SET
    recovered = _LAST_DOWN_SET - current_down
    if newly_down:
        send_telegram_alert(
            "ALERT — Growth Service/Website Down:\n"
            + "\n".join(f"- {name}: {health['checks'].get(name, {}).get('error', 'unreachable')}" for name in sorted(newly_down))
        )
    if recovered:
        send_telegram_alert("RECOVERED — Back Online:\n" + "\n".join(f"- {name}" for name in sorted(recovered)))
    _LAST_DOWN_SET = current_down

    today = datetime.date.today()
    for alert in health.get("spend_alerts") or []:
        if _LAST_SPEND_ALERT_DAY.get(alert) != today:
            send_telegram_alert(f"SPEND CAP WARNING: {alert}")
            _LAST_SPEND_ALERT_DAY[alert] = today


def run_imap_observation() -> None:
    for slug in list_businesses():
        try:
            cfg = load_business(slug)
            res = observe_imap_inbox(cfg)
            for msg in res.get("new_messages") or []:
                send_telegram_alert(
                    f"New Inbound Email (Observe-Only) — {cfg.name}\n"
                    f"From: {msg['sender']}\n"
                    f"Subject: {msg['subject']}\n"
                    f"Received: {msg['received']}\n"
                    f"Preview: {msg['preview']}\n\n"
                    "No reply was sent. Review before replying.",
                    cfg=cfg,
                )
        except Exception:
            log.exception("IMAP observation failed for business=%s", slug)


def run_social_sync() -> None:
    for slug in list_businesses():
        try:
            cfg = load_business(slug)
            res = sync_social_analytics(cfg)
            log.info("Social analytics sync business=%s result=%s", slug, res.get("platforms"))
        except Exception:
            log.exception("Social sync failed for business=%s", slug)


def run_morning_briefing() -> None:
    try:
        text = build_daily_briefing(include_health=True)
        res = send_telegram_alert(text)
        log.info("Morning briefing dispatched: %s", res)
    except Exception:
        log.exception("Morning briefing failed")


def run_weekly_strategy_cycle() -> None:
    """Every Monday 09:00: conversion-first analysis, web strategy research, persistent learning & proposal-only queue."""
    for slug in list_businesses():
        try:
            cfg = load_business(slug)
            res = run_weekly_strategy_review(cfg, include_web_research=True, queue_proposals=True)
            msg = (
                f"Weekly Conversion & Learning Digest — {cfg.name} ({res['date']})\n\n"
                f"{res['summary']}\n\n"
                f"New learnings saved: {len(res['saved_learning_ids'])}\n"
                f"Approval Inbox proposal ID: {res['proposal_id'] or 'none'}\n"
                "Mode: Observe + Propose Only (nothing published or sent without your approval)."
            )
            send_telegram_alert(msg, cfg=cfg)
            log.info("Weekly strategy review done business=%s learnings=%s proposal=%s", slug, res["saved_learning_ids"], res["proposal_id"])
        except Exception:
            log.exception("Weekly strategy review failed for business=%s", slug)


if __name__ == "__main__":
    log.info("Multi-Business 24/7 Observe-Only Growth Scheduler started.")
    last_daily_date: datetime.date | None = None
    last_briefing_date: datetime.date | None = None
    last_strategy_date: datetime.date | None = None
    last_health_ts = 0.0
    last_imap_ts = 0.0
    last_social_ts = 0.0

    while True:
        try:
            now = datetime.datetime.now()
            mono = time.monotonic()

            # 1. Every 5 minutes: service/website uptime & spend-cap watchdog
            if mono - last_health_ts >= 300:
                run_health_check()
                last_health_ts = mono

            # 2. Every 10 minutes (08:00-20:00): strictly read-only IMAP inbound email observer
            if 8 <= now.hour < 20 and (mono - last_imap_ts >= 600):
                run_imap_observation()
                last_imap_ts = mono

            # 3. Every 6 hours: read-only social analytics sync (when API keys configured)
            if mono - last_social_ts >= 21600:
                run_social_sync()
                last_social_ts = mono

            # 4. Daily 07:30: GSC/GA4 sync + Monday SEO/GEO crawl
            if now.hour == 7 and now.minute == 30 and last_daily_date != now.date():
                run_daily_cycle()
                last_daily_date = now.date()

            # 5. Daily 08:30: Proactive Telegram Morning Briefing
            if now.hour == 8 and now.minute == 30 and last_briefing_date != now.date():
                run_morning_briefing()
                last_briefing_date = now.date()

            # 6. Weekly Monday 09:00: AI Conversion Strategist, Web Research & Learning Loop (Propose-Only)
            if now.weekday() == 0 and now.hour == 9 and now.minute == 0 and last_strategy_date != now.date():
                run_weekly_strategy_cycle()
                last_strategy_date = now.date()
        except Exception:
            log.exception("Scheduler loop iteration error")
        time.sleep(30)
