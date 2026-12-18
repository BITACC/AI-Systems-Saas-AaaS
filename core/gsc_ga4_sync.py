"""
Live Google Search Console (GSC) & Google Analytics 4 (GA4) API Connector.
- Pulls daily search queries & page metrics directly via Google Search Console API
- Pulls GA4 sessions, engaged sessions, and key conversion events via GA4 Data API
- Uses a Google Cloud Service Account JSON file configured via GOOGLE_SERVICE_ACCOUNT_JSON in .env
- Gracefully reports setup instructions if credentials are not configured yet.
"""
from __future__ import annotations

import datetime
import os
from pathlib import Path
from .config import BusinessConfig
from .db import get_conn, now_iso, append_handoff


def sync_gsc_api(cfg: BusinessConfig, days: int = 28) -> dict:
    sa_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    site_url = cfg.raw.get("gsc_property") or cfg.website
    if not sa_path or not Path(sa_path).exists():
        return {
            "status": "not_configured",
            "message": "Set GOOGLE_SERVICE_ACCOUNT_JSON in .env (and add service account email as Restricted user in GSC) to enable live daily sync.",
            "fallback": "You can still import GSC CSV exports anytime with: python growth.py --business <slug> import-gsc <Queries.csv>",
        }

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        return {
            "status": "missing_dependency",
            "message": "Install google-api-python-client and google-auth: pip install google-api-python-client google-auth",
        }

    creds = service_account.Credentials.from_service_account_file(
        sa_path, scopes=["https://www.googleapis.com/auth/webmasters.readonly"]
    )
    service = build("searchconsole", "v1", credentials=creds)
    end_dt = datetime.date.today() - datetime.timedelta(days=2)
    start_dt = end_dt - datetime.timedelta(days=days)
    snap = end_dt.isoformat()
    total_rows = 0

    for dim in ("query", "page"):
        body = {
            "startDate": start_dt.isoformat(),
            "endDate": end_dt.isoformat(),
            "dimensions": [dim],
            "rowLimit": 500,
        }
        resp = service.searchanalytics().query(siteUrl=site_url, body=body).execute()
        rows = []
        for item in resp.get("rows", []):
            val = item["keys"][0]
            rows.append((
                snap,
                dim,
                val,
                int(item.get("clicks", 0)),
                int(item.get("impressions", 0)),
                round(float(item.get("ctr", 0.0)) * 100.0, 2),
                round(float(item.get("position", 0.0)), 2),
            ))
        with get_conn(cfg) as con:
            con.executemany(
                """
                INSERT INTO gsc_metrics (snapshot_date, dimension_type, dimension_value, clicks, impressions, ctr, position)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(snapshot_date, dimension_type, dimension_value)
                DO UPDATE SET clicks=excluded.clicks, impressions=excluded.impressions, ctr=excluded.ctr, position=excluded.position
                """,
                rows,
            )
            con.commit()
        total_rows += len(rows)

    append_handoff(cfg, f"Live GSC API sync completed for {site_url}: {total_rows} rows ({start_dt} to {end_dt}).")
    return {"status": "ok", "site_url": site_url, "rows_synced": total_rows, "snapshot": snap}


def sync_ga4_api(cfg: BusinessConfig, days: int = 28) -> dict:
    sa_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "")
    prop_id = str(cfg.raw.get("ga4_property_id") or os.getenv(f"{cfg.slug.upper()}_GA4_PROPERTY_ID", ""))
    if not sa_path or not Path(sa_path).exists() or not prop_id:
        return {
            "status": "not_configured",
            "message": "Set GOOGLE_SERVICE_ACCOUNT_JSON in .env and ga4_property_id in business.yaml to enable live GA4 conversion tracking.",
        }
    try:
        from google.analytics.data_v1beta import BetaAnalyticsDataClient
        from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest
        from google.oauth2 import service_account
    except ImportError:
        return {
            "status": "missing_dependency",
            "message": "Install google-analytics-data: pip install google-analytics-data",
        }

    creds = service_account.Credentials.from_service_account_file(sa_path)
    client = BetaAnalyticsDataClient(credentials=creds)
    req = RunReportRequest(
        property=f"properties/{prop_id}",
        dimensions=[Dimension(name="pagePath")],
        metrics=[Metric(name="sessions"), Metric(name="engagedSessions"), Metric(name="conversions")],
        date_ranges=[DateRange(start_date=f"{days}daysAgo", end_date="today")],
        limit=50,
    )
    resp = client.run_report(req)
    summary = [
        {
            "page": r.dimension_values[0].value,
            "sessions": int(r.metric_values[0].value),
            "engaged": int(r.metric_values[1].value),
            "conversions": int(r.metric_values[2].value),
        }
        for r in resp.rows
    ]
    with get_conn(cfg) as con:
        con.execute(
            "INSERT INTO market_intel (category, title, summary, source_url, action_item, created_at) VALUES ('GA4-Snapshot', ?, ?, ?, ?, ?)",
            (
                f"GA4 {days}d Funnel Snapshot ({len(summary)} pages)",
                str(summary[:10]),
                cfg.website,
                "Review high-session / low-conversion pages in CRO tab",
                now_iso(),
            ),
        )
        con.commit()
    append_handoff(cfg, f"Live GA4 sync completed: {len(summary)} pages captured.")
    return {"status": "ok", "pages": len(summary), "top_pages": summary[:10]}
