"""
24/7 Multi-Business Automated Growth Scheduler (for Hostinger VPS / Docker / local daemon).
Runs recurring maintenance loops across all configured businesses with structured logging
and per-business error isolation so one transient API failure never stops the loop.
Run: python -m core.scheduler
"""
from __future__ import annotations

import datetime
import logging
import time
from .config import list_businesses, load_business
from .db import append_handoff, init_db
from .audit_runner import run_live_seo_audit
from .gsc_ga4_sync import sync_gsc_api, sync_ga4_api

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [growth-scheduler] %(message)s",
)
log = logging.getLogger("growth.scheduler")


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


if __name__ == "__main__":
    log.info("Multi-Business Growth Scheduler started (runs daily at 07:30).")
    last_run_date = None
    while True:
        try:
            now = datetime.datetime.now()
            if now.hour == 7 and now.minute == 30 and last_run_date != now.date():
                run_daily_cycle()
                last_run_date = now.date()
        except Exception:
            log.exception("Scheduler loop iteration error")
        time.sleep(30)
