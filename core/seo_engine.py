"""
SEO, AI-Search (GEO), and Google Search Console (GSC) continuous improvement engine.
- Imports official Google Search Console CSV exports (Queries.csv / Pages.csv)
- Automatically flags high-leverage SEO quick wins (Position 4-20, High Impressions, Low CTR)
- Logs and tracks Technical SEO / Schema / GEO issues from claude-seo or Semrush audits
"""
from __future__ import annotations

import csv
import datetime
from pathlib import Path
from .config import BusinessConfig
from .db import get_conn, now_iso, append_handoff


def _parse_pct(val: str) -> float:
    s = (val or "").strip().replace("%", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _parse_float(val: str) -> float:
    s = (val or "").strip().replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _parse_int(val: str) -> int:
    s = (val or "").strip().replace(",", "").replace(" ", "")
    try:
        return int(float(s))
    except ValueError:
        return 0


def import_gsc_csv(cfg: BusinessConfig, csv_path: Path, snapshot_date: str = "") -> int:
    """Import a Google Search Console Queries.csv or Pages.csv export into gsc_metrics."""
    if not csv_path.exists():
        raise FileNotFoundError(f"GSC CSV not found: {csv_path}")
    snap = snapshot_date or datetime.date.today().isoformat()
    fname = csv_path.name.lower()
    dim_type = "page" if "page" in fname else "query"

    inserted = 0
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            return 0
        key_col = reader.fieldnames[0]
        rows = []
        for r in reader:
            val = (r.get(key_col) or "").strip()
            if not val:
                continue
            clicks = _parse_int(r.get("Clicks") or r.get("Clics") or "0")
            impr = _parse_int(r.get("Impressions") or "0")
            ctr = _parse_pct(r.get("CTR") or "0")
            pos = _parse_float(r.get("Position") or "0")
            rows.append((snap, dim_type, val, clicks, impr, ctr, pos))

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
        inserted = len(rows)

    append_handoff(cfg, f"Imported {inserted} GSC {dim_type} rows from {csv_path.name} (snapshot {snap}).")
    return inserted


def find_gsc_quick_wins(cfg: BusinessConfig, min_impressions: int = 10, limit: int = 20) -> list[dict]:
    """Identify high-impression, low-CTR or page-2 striking-distance queries/pages to optimize first."""
    with get_conn(cfg) as con:
        rows = con.execute(
            """
            SELECT snapshot_date, dimension_type, dimension_value, clicks, impressions, ctr, position
            FROM gsc_metrics
            WHERE impressions >= ? AND (ctr < 3.0 OR position BETWEEN 4.0 AND 25.0)
            ORDER BY impressions DESC, position ASC
            LIMIT ?
            """,
            (min_impressions, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def add_seo_task(
    cfg: BusinessConfig,
    category: str,
    page_url: str,
    issue: str,
    recommendation: str,
    impact: str = "High",
    verification_check: str = "",
) -> int:
    with get_conn(cfg) as con:
        cur = con.execute(
            """
            INSERT INTO seo_audits (audit_date, category, page_url, issue, impact, recommendation, verification_check, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', ?)
            """,
            (datetime.date.today().isoformat(), category, page_url, issue, impact, recommendation, verification_check, now_iso()),
        )
        con.commit()
        return cur.lastrowid
