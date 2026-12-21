"""
Universal CLI for the Multi-Business AI Growth Platform.
Examples:
  python growth.py --business spg status
  python growth.py --business spg seo
  python growth.py --business spg gsc-wins
  python growth.py --business spg cro
  python growth.py --business spg content
  python growth.py --business spg social
  python growth.py --business spg import-gsc path/to/Queries.csv
  python growth.py --business spg serve --port 8790
"""
from __future__ import annotations

import argparse
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)
from core.config import list_businesses, load_business
from core.db import get_conn, get_summary, init_db
from core.seo_engine import find_gsc_quick_wins, import_gsc_csv
from core.cro_engine import list_experiments
from core.audit_runner import run_live_seo_audit
from core.gsc_ga4_sync import sync_gsc_api, sync_ga4_api
from core.db_sync import backup_local, sync_postgres_to_sqlite, sync_sqlite_to_postgres
from core.observer import build_daily_briefing, observe_imap_inbox, send_telegram_alert, sync_social_analytics
from core.strategist import analyze_media_asset, run_weekly_strategy_review


def main() -> None:
    ap = argparse.ArgumentParser(description="Multi-Business AI Growth Platform CLI")
    ap.add_argument("--business", "-b", default="spg", help=f"Business slug ({', '.join(list_businesses())})")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("businesses", help="List all configured businesses")
    sub.add_parser("init", help="Initialize database schema for the selected business")
    sub.add_parser("status", help="Show full 6-pillar dashboard summary")
    sub.add_parser("seo", help="List open Technical SEO & GEO/AI-Search tasks")
    sub.add_parser("gsc-wins", help="Show Google Search Console low-CTR / striking-distance quick wins")
    sub.add_parser("cro", help="List Conversion Rate Optimization experiments")
    sub.add_parser("content", help="List website content & editorial pipeline")
    sub.add_parser("social", help="List social media schedule & posts")
    sub.add_parser("crm", help="List top prospects & active deals")
    sub.add_parser("audit", help="Run a live Technical SEO, Schema & GEO crawl on the website")
    sub.add_parser("sync-gsc", help="Sync live Google Search Console + GA4 metrics via API")

    p_gsc = sub.add_parser("import-gsc", help="Import a Google Search Console CSV export")
    p_gsc.add_argument("csv_path", help="Path to Queries.csv or Pages.csv")
    p_gsc.add_argument("--date", default="", help="Snapshot date YYYY-MM-DD (defaults to today)")

    p_srv = sub.add_parser("serve", help="Start the multi-business FastAPI web dashboard")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8790)

    p_sync = sub.add_parser("sync-db", help="Sync between local SQLite .db and PostgreSQL or create an online backup")
    p_sync.add_argument("--direction", choices=("sqlite-to-pg", "pg-to-sqlite", "backup-local"), default="backup-local")

    p_obs = sub.add_parser("observe", help="Run observe-only health, business state, and optional read-only IMAP check (never sends)")
    p_obs.add_argument("--all", action="store_true", help="Observe all configured businesses")
    p_obs.add_argument("--check-imap", action="store_true", help="Also run read-only IMAP inbox check")
    p_obs.add_argument("--notify", action="store_true", help="Send the briefing to Telegram Admin chat")

    p_strat = sub.add_parser("strategist", help="Run conversion-first weekly AI strategist, web research & learning loop (propose-only)")
    p_strat.add_argument("--no-web", action="store_true", help="Skip live Google Search strategy research")
    p_strat.add_argument("--no-propose", action="store_true", help="Do not queue Approval Inbox proposals")
    p_strat.add_argument("--notify", action="store_true", help="Send digest to Telegram Admin chat")

    p_media = sub.add_parser("analyze-media", help="Multimodal Gemini video/image analysis correlated with performance metrics")
    p_media.add_argument("file_path", help="Path to local .mp4, .jpg, or .png creative")
    p_media.add_argument("--views", type=int, default=0)
    p_media.add_argument("--clicks", type=int, default=0)
    p_media.add_argument("--conversions", type=int, default=0)

    args = ap.parse_args()

    if args.cmd == "businesses":
        for slug in list_businesses():
            c = load_business(slug)
            print(f"- {slug:18s} | {c.business_model:30s} | {c.name} ({c.website})")
        return

    cfg = load_business(args.business)

    if args.cmd == "init":
        init_db(cfg)
        print(f"Initialized DB for '{cfg.slug}' at {cfg.db_path}")
        return

    init_db(cfg)

    if args.cmd == "status":
        s = get_summary(cfg)
        print(f"=== {s['name']} ({s['business']}) — {s['business_model']} ===")
        print(f"Website: {s['website']}")
        print(f"Active Modules: {', '.join(s['active_modules'])}")
        print(f"Open SEO/GEO Tasks: {s['open_seo_tasks']} | Active CRO Experiments: {s['active_cro_experiments']}")
        for k, v in s["counts"].items():
            print(f"  - {k:20s}: {v}")
        return

    if args.cmd == "seo":
        with get_conn(cfg) as con:
            rows = con.execute("SELECT id, impact, category, page_url, issue, status FROM seo_audits ORDER BY id").fetchall()
        for r in rows:
            print(f"[{r['id']}] ({r['impact']}/{r['status']}) {r['category']} | {r['page_url']} -> {r['issue']}")
        return

    if args.cmd == "import-gsc":
        n = import_gsc_csv(cfg, Path(args.csv_path), snapshot_date=args.date)
        print(f"Imported {n} GSC rows into {cfg.db_path}")
        return

    if args.cmd == "gsc-wins":
        wins = find_gsc_quick_wins(cfg)
        if not wins:
            print("No GSC quick wins found yet. Run: python growth.py --business spg import-gsc <Queries.csv>")
            return
        for w in wins:
            print(f"- [{w['dimension_type']}] {w['dimension_value']} | impr={w['impressions']} clicks={w['clicks']} ctr={w['ctr']:.1f}% pos={w['position']:.1f}")
        return

    if args.cmd == "cro":
        for e in list_experiments(cfg):
            print(f"[{e['id']}] ({e['status']}) {e['name']} | {e['page_url']} | Metric: {e['primary_metric']}")
        return

    if args.cmd == "content":
        with get_conn(cfg) as con:
            rows = con.execute("SELECT id, status, content_type, title, target_keyword FROM content_pipeline ORDER BY id").fetchall()
        for r in rows:
            print(f"[{r['id']}] ({r['status']}) [{r['content_type']}] {r['title']} | kw: {r['target_keyword']}")
        return

    if args.cmd == "social":
        with get_conn(cfg) as con:
            rows = con.execute("SELECT id, status, platform, format, scheduled_at, title FROM social_posts ORDER BY id").fetchall()
        for r in rows:
            print(f"[{r['id']}] ({r['status']}) {r['platform']} {r['format']} ({r['scheduled_at']}) -> {r['title']}")
        return

    if args.cmd == "crm":
        with get_conn(cfg) as con:
            rows = con.execute("SELECT id, tier, stage, company, country, contact_person FROM prospects ORDER BY score DESC LIMIT 25").fetchall()
        for r in rows:
            print(f"[{r['id']}] Tier {r['tier']} | {r['stage']:10s} | {r['company']} ({r['country']}) - {r['contact_person']}")
        return

    if args.cmd == "audit":
        res = run_live_seo_audit(cfg)
        print(f"AUDIT COMPLETE ({res['website']}): {res['pages_checked']} pages checked, {res['new_issues_logged']} new issues logged.")
        for line in res.get("findings", []):
            print(" ", line)
        return

    if args.cmd == "sync-gsc":
        print("GSC:", sync_gsc_api(cfg))
        print("GA4:", sync_ga4_api(cfg))
        return

    if args.cmd == "sync-db":
        if args.direction == "backup-local":
            dest = backup_local(cfg)
            print(f"Created verified online SQLite backup at {dest}")
        elif args.direction == "sqlite-to-pg":
            counts = sync_sqlite_to_postgres(cfg)
            print(f"Synced local SQLite -> PostgreSQL for '{cfg.slug}': {counts}")
        elif args.direction == "pg-to-sqlite":
            res = sync_postgres_to_sqlite(cfg)
            print(f"Synced PostgreSQL -> local SQLite for '{cfg.slug}': {res}")
        return

    if args.cmd == "serve":
        import uvicorn
        uvicorn.run("core.server:app", host=args.host, port=args.port, reload=False)
        return

    if args.cmd == "observe":
        target_slugs = list_businesses() if args.all else [cfg.slug]
        briefing = build_daily_briefing(target_slugs, include_health=True)
        print(briefing)
        if args.check_imap:
            for s in target_slugs:
                c = load_business(s)
                res = observe_imap_inbox(c)
                print(f"[IMAP {s}] status={res.get('status')} new={len(res.get('new_messages') or [])}")
        if args.notify:
            print("Telegram:", send_telegram_alert(briefing))
        return

    if args.cmd == "strategist":
        res = run_weekly_strategy_review(
            cfg,
            include_web_research=not args.no_web,
            queue_proposals=not args.no_propose,
        )
        print(f"=== Weekly Conversion Strategist ({cfg.name}) ===")
        print(res["summary"])
        print(f"Saved learnings: {res['saved_learning_ids']} | Proposal ID: {res['proposal_id']} | Web research: {res['web_research_status']}")
        if res.get("web_sources"):
            print("Web sources:", [s["url"] for s in res["web_sources"]])
        if args.notify:
            print("Telegram:", send_telegram_alert(f"Weekly Conversion Digest — {cfg.name}\n\n{res['summary']}"))
        return

    if args.cmd == "analyze-media":
        metrics = {"views": args.views, "clicks": args.clicks, "conversions": args.conversions} if any((args.views, args.clicks, args.conversions)) else None
        res = analyze_media_asset(cfg, args.file_path, metrics=metrics, save_learning=True)
        print(res)
        return


if __name__ == "__main__":
    main()
