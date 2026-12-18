"""
Conversion Rate Optimization (CRO) engine.
Tracks structured conversion hypotheses, A/B or sequential experiments, and verified CVR uplift.
"""
from __future__ import annotations

from .config import BusinessConfig
from .db import get_conn, now_iso, append_handoff


def add_experiment(
    cfg: BusinessConfig,
    name: str,
    page_url: str,
    funnel_stage: str,
    hypothesis: str,
    change_summary: str,
    primary_metric: str,
    baseline_value: float | None = None,
) -> int:
    with get_conn(cfg) as con:
        cur = con.execute(
            """
            INSERT INTO cro_experiments
            (name, page_url, funnel_stage, hypothesis, change_summary, primary_metric, baseline_value, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Planned', ?)
            """,
            (name, page_url, funnel_stage, hypothesis, change_summary, primary_metric, baseline_value, now_iso()),
        )
        con.commit()
        exp_id = cur.lastrowid
    append_handoff(cfg, f"Added CRO experiment #{exp_id}: {name} on {page_url}")
    return exp_id


def list_experiments(cfg: BusinessConfig) -> list[dict]:
    with get_conn(cfg) as con:
        rows = con.execute(
            "SELECT * FROM cro_experiments ORDER BY CASE status WHEN 'Running' THEN 1 WHEN 'Planned' THEN 2 WHEN 'Winner' THEN 3 ELSE 4 END, id ASC"
        ).fetchall()
    return [dict(r) for r in rows]
