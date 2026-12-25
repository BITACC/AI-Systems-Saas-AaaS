"""
Unified 11-table SQLite database engine (PostgreSQL-ready schema) for any business tenant.
Covers all 6 growth pillars:
  1. seo_audits          (Technical SEO, GEO/AI-Search, Schema, CWV issues & scores)
  2. gsc_metrics         (Google Search Console queries & pages over time)
  3. cro_experiments     (Conversion Rate Optimization hypotheses, variants & winners)
  4. content_pipeline    (Landing pages, technical blogs, whitepapers, refresh cycles)
  5. social_posts        (LinkedIn, YouTube, Instagram, Facebook, TikTok schedule & metrics)
  6. prospects           (ABM enterprise accounts OR B2B product importers)
  7. interactions        (Multichannel emails, LinkedIn, calls, demos, social DMs)
  8. proposals_quotes    (Consulting RFPs/proposals OR FOB/CIF export quotes)
  9. market_intel        (Competitors, tenders, regulations, industry signals)
 10. suppliers_internal  (ADMIN-ONLY — physical product businesses only)
 11. freight_rates       (ADMIN-ONLY — physical product businesses only)
"""
from __future__ import annotations

from contextlib import contextmanager
import datetime
import os
import re
import sqlite3
from pathlib import Path
from typing import Any
from .config import BusinessConfig

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS seo_audits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_date TEXT NOT NULL,
    category TEXT NOT NULL,           -- Technical, GEO/AI-Search, Schema, On-Page, CWV, Internal-Links
    page_url TEXT NOT NULL,
    issue TEXT NOT NULL,
    impact TEXT DEFAULT 'High',       -- Critical, High, Medium, Low
    recommendation TEXT NOT NULL,
    verification_check TEXT DEFAULT '',
    status TEXT DEFAULT 'Open',       -- Open, In Progress, Fixed, Verified
    owner TEXT DEFAULT 'AI-Growth',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS gsc_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date TEXT NOT NULL,
    dimension_type TEXT NOT NULL,     -- query | page
    dimension_value TEXT NOT NULL,
    clicks INTEGER DEFAULT 0,
    impressions INTEGER DEFAULT 0,
    ctr REAL DEFAULT 0.0,
    position REAL DEFAULT 0.0,
    UNIQUE(snapshot_date, dimension_type, dimension_value)
);

CREATE TABLE IF NOT EXISTS cro_experiments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    page_url TEXT NOT NULL,
    funnel_stage TEXT NOT NULL,       -- Hero/Hook, Demo Engagement, Lead Capture, Booking/RFP
    hypothesis TEXT NOT NULL,
    change_summary TEXT NOT NULL,
    primary_metric TEXT NOT NULL,     -- e.g., Demo-to-Call CVR, Form Submit Rate
    baseline_value REAL,
    variant_value REAL,
    status TEXT DEFAULT 'Planned',    -- Planned, Running, Winner, Discarded
    started_at TEXT,
    ended_at TEXT,
    notes TEXT DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS content_pipeline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content_type TEXT NOT NULL,       -- Landing Page, Technical Article, Case Study, Whitepaper, Demo Guide
    target_keyword TEXT DEFAULT '',
    target_audience TEXT DEFAULT '',
    target_url TEXT DEFAULT '',
    search_intent TEXT DEFAULT '',    -- Commercial, Informational, Navigational, Technical-Evaluation
    cta_goal TEXT DEFAULT '',
    status TEXT DEFAULT 'Idea',       -- Idea, Briefed, Drafted, Review, Published, Refresh
    scheduled_date TEXT DEFAULT '',
    file_path TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS social_posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,           -- LinkedIn, YouTube, Instagram, Facebook, TikTok
    format TEXT NOT NULL,             -- Native PDF, Short/Reel, Technical Post, Demo Video, Carousel
    language TEXT DEFAULT 'EN',
    title TEXT NOT NULL,
    copy TEXT DEFAULT '',
    asset_path TEXT DEFAULT '',
    scheduled_at TEXT DEFAULT '',
    status TEXT DEFAULT 'Planned',    -- Planned, Ready, Scheduled, Published
    impressions INTEGER DEFAULT 0,
    clicks INTEGER DEFAULT 0,
    conversions INTEGER DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prospects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company TEXT NOT NULL,
    country TEXT DEFAULT '',
    industry TEXT DEFAULT '',
    company_size TEXT DEFAULT '',
    contact_person TEXT DEFAULT '',
    role_title TEXT DEFAULT '',
    email TEXT DEFAULT '',
    phone TEXT DEFAULT '',
    linkedin_url TEXT DEFAULT '',
    website TEXT DEFAULT '',
    tier TEXT DEFAULT 'B',            -- A, B, C
    score INTEGER DEFAULT 50,
    stage TEXT DEFAULT 'New',         -- New, Researched, Contacted, Responded, Discovery, Proposal, Won, Lost, Bounced
    next_followup TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER,
    channel TEXT NOT NULL,            -- Email, LinkedIn, Demo, Call, Social-DM, Website-Form
    direction TEXT DEFAULT 'outbound',
    subject TEXT DEFAULT '',
    body TEXT NOT NULL,
    agent_model TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (prospect_id) REFERENCES prospects(id)
);

CREATE TABLE IF NOT EXISTS proposals_quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prospect_id INTEGER,
    company TEXT NOT NULL,
    country TEXT DEFAULT '',
    title_or_product TEXT NOT NULL,
    scope_or_incoterm TEXT DEFAULT '',
    value_amount REAL DEFAULT 0.0,
    currency TEXT DEFAULT 'EUR',
    status TEXT DEFAULT 'Draft',      -- Draft, Sent, Negotiating, Accepted, Declined
    valid_until TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (prospect_id) REFERENCES prospects(id)
);

CREATE TABLE IF NOT EXISTS market_intel (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,           -- Competitor, Tender, Regulation, Keyword-Trend, Industry-Event
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    source_url TEXT DEFAULT '',
    action_item TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS suppliers_internal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_name TEXT NOT NULL,
    country TEXT DEFAULT '',
    product TEXT NOT NULL,
    unit_cost REAL,
    currency TEXT DEFAULT 'USD',
    terms TEXT DEFAULT '',
    valid_until TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS freight_rates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    origin_port TEXT NOT NULL,
    dest_port TEXT NOT NULL,
    container_type TEXT DEFAULT '20GP',
    rate_usd REAL,
    valid_until TEXT DEFAULT '',
    notes TEXT DEFAULT '',
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS agent_proposals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    tier TEXT NOT NULL,               -- read_only | draft | external_write
    summary TEXT DEFAULT '',
    payload_json TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    status TEXT NOT NULL,             -- proposed | executing | executed | uncertain | rejected
    result_json TEXT DEFAULT '',
    error_text TEXT DEFAULT '',
    requested_by TEXT NOT NULL,
    approver TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(tenant_id, idempotency_key)
);

CREATE TABLE IF NOT EXISTS spend_reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL,
    run_id TEXT NOT NULL,
    day_utc TEXT NOT NULL,
    channel TEXT DEFAULT 'chat',
    estimated_cost_usd REAL NOT NULL,
    actual_cost_usd REAL,
    tokens INTEGER DEFAULT 0,
    status TEXT NOT NULL,             -- reserved | settled | released
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS external_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL,
    source TEXT NOT NULL,             -- e.g. muse, n8n, zapier, custom
    event_type TEXT NOT NULL,         -- e.g. social_post_published, content_created, interaction_logged, market_intel, activity
    idempotency_key TEXT NOT NULL,
    title TEXT DEFAULT '',
    summary TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    payload_hash TEXT NOT NULL,
    linked_table TEXT DEFAULT '',
    linked_row_id INTEGER,
    reported_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(tenant_id, source, idempotency_key)
);

CREATE TABLE IF NOT EXISTS social_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    post_ref TEXT NOT NULL,
    views INTEGER DEFAULT 0,
    engagements INTEGER DEFAULT 0,
    whatsapp_clicks INTEGER DEFAULT 0,
    recorded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS marketing_learnings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,           -- social_video | social_image | conversion_cro | seo_gsc | outreach_bd | external_hypothesis
    status TEXT DEFAULT 'verified',   -- verified | hypothesis | testing | discarded
    finding TEXT NOT NULL,
    evidence TEXT NOT NULL,
    action_change TEXT NOT NULL,
    conversion_impact TEXT DEFAULT '',
    media_ref TEXT DEFAULT '',
    source_url TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS org_connectors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    channel TEXT NOT NULL UNIQUE,
    config_enc TEXT NOT NULL,
    enabled INTEGER DEFAULT 1,
    status TEXT DEFAULT 'configured',
    last_tested_at TEXT DEFAULT '',
    last_test_note TEXT DEFAULT '',
    updated_by TEXT DEFAULT '',
    updated_at TEXT NOT NULL
);
"""


def now_iso() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip()


def is_postgres_enabled() -> bool:
    url = database_url().lower()
    return url.startswith("postgresql://") or url.startswith("postgres://")


def pg_schema_name(slug: str) -> str:
    safe = re.sub(r"[^a-z0-9_]", "_", slug.lower())
    return f"biz_{safe}"


def sqlite_to_pg_sql(sql: str) -> str:
    """Translates SQLite-style DDL/DML (? placeholders, AUTOINCREMENT, types) to PostgreSQL syntax."""
    out = sql.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    out = re.sub(r"\bINTEGER\s+PRIMARY\s+KEY\b", "SERIAL PRIMARY KEY", out, flags=re.IGNORECASE)
    out = re.sub(r"\bDATETIME\b", "TEXT", out, flags=re.IGNORECASE)
    out = re.sub(r"\bBLOB\b", "BYTEA", out, flags=re.IGNORECASE)
    out = out.replace("PRAGMA ", "-- PRAGMA ")
    # Replace bare ? placeholders outside single-quoted literals with %s
    result = []
    in_quote = False
    for ch in out:
        if ch == "'":
            in_quote = not in_quote
            result.append(ch)
        elif ch == "?" and not in_quote:
            result.append("%s")
        else:
            result.append(ch)
    return "".join(result)


class _PgCursorProxy:
    def __init__(self, cur) -> None:
        self._cur = cur
        self.lastrowid = None

    @property
    def rowcount(self) -> int:
        return self._cur.rowcount

    def fetchone(self):
        return self._cur.fetchone()

    def fetchall(self):
        return self._cur.fetchall()


class _PgConnProxy:
    """Thin compatibility wrapper so existing sqlite3-style callers work transparently on PostgreSQL."""
    def __init__(self, raw_con, schema: str) -> None:
        self._con = raw_con
        self._schema = schema

    def execute(self, sql: str, params: tuple | list = ()):
        q = sqlite_to_pg_sql(sql).strip()
        if q.startswith("-- PRAGMA"):
            cur = self._con.cursor()
            cur.execute("SELECT 'wal'")
            return _PgCursorProxy(cur)
        is_insert = q.upper().startswith("INSERT INTO ") and "RETURNING " not in q.upper()
        cur = self._con.cursor()
        if is_insert:
            self._con.execute("SAVEPOINT _pg_proxy_ins")
            try:
                cur.execute(q + " RETURNING id", params)
                row = cur.fetchone()
                self._con.execute("RELEASE SAVEPOINT _pg_proxy_ins")
                proxy = _PgCursorProxy(cur)
                proxy.lastrowid = row["id"] if row and "id" in row else None
                return proxy
            except Exception:
                self._con.execute("ROLLBACK TO SAVEPOINT _pg_proxy_ins")
                self._con.execute("RELEASE SAVEPOINT _pg_proxy_ins")
                cur = self._con.cursor()
                cur.execute(q, params)
                return _PgCursorProxy(cur)
        self._con.execute("SAVEPOINT _pg_proxy_q")
        try:
            cur.execute(q, params)
            self._con.execute("RELEASE SAVEPOINT _pg_proxy_q")
            return _PgCursorProxy(cur)
        except Exception as exc:
            self._con.execute("ROLLBACK TO SAVEPOINT _pg_proxy_q")
            self._con.execute("RELEASE SAVEPOINT _pg_proxy_q")
            if exc.__class__.__name__ in ("UndefinedTable", "UndefinedColumn"):
                raise sqlite3.OperationalError(str(exc)) from exc
            raise

    def executescript(self, script: str) -> None:
        pg_script = sqlite_to_pg_sql(script)
        for stmt in pg_script.split(";"):
            s = stmt.strip()
            if s and not s.startswith("--"):
                self._con.cursor().execute(s)

    def commit(self) -> None:
        self._con.commit()

    def rollback(self) -> None:
        self._con.rollback()


class _HybridRow(dict):
    """Dict-like row that also supports integer indexing (row[0]) just like sqlite3.Row."""
    def __init__(self, columns: list[str], values: tuple) -> None:
        super().__init__(zip(columns, values))
        self._values = values

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)


def _hybrid_row_factory(cursor):
    cols = [d.name for d in cursor.description] if cursor.description else []
    def make_row(values):
        return _HybridRow(cols, values)
    return make_row


@contextmanager
def get_conn(cfg: BusinessConfig, immediate: bool = False):
    if is_postgres_enabled():
        import psycopg

        schema = pg_schema_name(cfg.slug)
        raw = psycopg.connect(database_url(), row_factory=_hybrid_row_factory, autocommit=False)
        try:
            with raw.cursor() as c:
                c.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
                c.execute(f'SET search_path TO "{schema}", public')
            raw.commit()
            proxy = _PgConnProxy(raw, schema)
            yield proxy
            raw.commit()
        except Exception:
            raw.rollback()
            raise
        finally:
            raw.close()
        return

    cfg.db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(cfg.db_path, timeout=15.0, isolation_level=None if immediate else "")
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL;")
    con.execute("PRAGMA busy_timeout=10000;")
    con.execute("PRAGMA foreign_keys=ON;")
    try:
        if immediate:
            con.execute("BEGIN IMMEDIATE;")
        yield con
        if immediate and con.in_transaction:
            con.execute("COMMIT;")
    except Exception:
        if immediate and con.in_transaction:
            con.execute("ROLLBACK;")
        raise
    finally:
        con.close()


def backup_sqlite_db(src_path: Path, dest_path: Path) -> Path:
    """Creates a transactionally consistent online backup of a SQLite WAL database."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_dest = dest_path.with_suffix(".db.tmp")
    src = sqlite3.connect(src_path, timeout=15.0)
    dst = sqlite3.connect(tmp_dest, timeout=15.0)
    try:
        src.backup(dst)
        check = dst.execute("PRAGMA integrity_check;").fetchone()[0]
        if check != "ok":
            raise RuntimeError(f"SQLite backup integrity check failed: {check}")
    finally:
        dst.close()
        src.close()
    os.replace(tmp_dest, dest_path)
    return dest_path


def init_db(cfg: BusinessConfig) -> None:
    with get_conn(cfg) as con:
        con.executescript(SCHEMA_SQL)
        con.commit()


def append_handoff(cfg: BusinessConfig, note: str) -> None:
    cfg.handoff_path.parent.mkdir(parents=True, exist_ok=True)
    ts = now_iso()
    if not cfg.handoff_path.exists():
        cfg.handoff_path.write_text(
            f"# {cfg.name} — Shared AI Growth Handoff Log\n\n"
            f"- **Business Slug:** `{cfg.slug}`\n"
            f"- **Model:** `{cfg.business_model}`\n"
            f"- **Website:** {cfg.website}\n\n"
            f"## Activity Log\n",
            encoding="utf-8",
        )
    with cfg.handoff_path.open("a", encoding="utf-8") as f:
        f.write(f"- **[{ts}]** {note}\n")


def get_summary(cfg: BusinessConfig, role: str = "admin") -> dict:
    with get_conn(cfg) as con:
        tables = [
            "seo_audits", "gsc_metrics", "cro_experiments", "content_pipeline",
            "social_posts", "prospects", "interactions", "proposals_quotes", "market_intel",
        ]
        counts = {}
        for t in tables:
            try:
                counts[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            except sqlite3.OperationalError:
                counts[t] = 0
        # Also detect legacy Golden Leopard tables seamlessly
        for legacy, target in [("quotes", "proposals_quotes"), ("social_metrics", "social_posts")]:
            if counts.get(target, 0) == 0:
                try:
                    counts[target] = con.execute(f"SELECT count(*) FROM {legacy}").fetchone()[0]
                except sqlite3.OperationalError:
                    pass
        if role == "admin":
            for t in ("suppliers_internal", "freight_rates"):
                try:
                    counts[t] = con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                except sqlite3.OperationalError:
                    counts[t] = 0
            if counts.get("suppliers_internal", 0) == 0:
                try:
                    counts["suppliers_internal"] = con.execute("SELECT count(*) FROM suppliers").fetchone()[0]
                except sqlite3.OperationalError:
                    pass
            try:
                sq = con.execute("SELECT count(*) FROM supplier_quotes").fetchone()[0]
                if sq:
                    counts["supplier_quotes"] = sq
            except sqlite3.OperationalError:
                pass
        try:
            open_seo = con.execute("SELECT count(*) FROM seo_audits WHERE status != 'Verified' AND status != 'Fixed'").fetchone()[0]
        except sqlite3.OperationalError:
            open_seo = 0
        try:
            active_cro = con.execute("SELECT count(*) FROM cro_experiments WHERE status IN ('Planned','Running')").fetchone()[0]
        except sqlite3.OperationalError:
            active_cro = 0
        try:
            pending_approvals = con.execute(
                "SELECT count(*) FROM agent_proposals WHERE tenant_id = ? AND status = 'proposed'",
                (cfg.slug,),
            ).fetchone()[0]
        except sqlite3.OperationalError:
            pending_approvals = 0
        try:
            ext_events = con.execute(
                "SELECT count(*) FROM external_events WHERE tenant_id = ?",
                (cfg.slug,),
            ).fetchone()[0]
        except sqlite3.OperationalError:
            ext_events = 0
    counts["agent_proposals"] = pending_approvals
    counts["external_events"] = ext_events
    return {
        "business": cfg.slug,
        "name": cfg.name,
        "business_model": cfg.business_model,
        "website": cfg.website,
        "active_modules": cfg.active_modules,
        "counts": counts,
        "open_seo_tasks": open_seo,
        "active_cro_experiments": active_cro,
        "pending_approvals": pending_approvals,
    }


def get_analytics(cfg: BusinessConfig) -> dict:
    """Computes lightweight chart breakdowns for the Overview dashboard."""
    def _group(con: sqlite3.Connection, sql: str) -> list[dict]:
        try:
            return [{"label": r[0] or "Unspecified", "count": r[1]} for r in con.execute(sql).fetchall()]
        except sqlite3.OperationalError:
            return []

    with get_conn(cfg) as con:
        return {
            "prospects_by_stage": _group(con, "SELECT stage, count(*) c FROM prospects GROUP BY stage ORDER BY c DESC LIMIT 8"),
            "prospects_by_country": _group(con, "SELECT country, count(*) c FROM prospects WHERE country != '' GROUP BY country ORDER BY c DESC LIMIT 8"),
            "interactions_by_channel": _group(con, "SELECT channel, count(*) c FROM interactions GROUP BY channel ORDER BY c DESC LIMIT 8"),
            "social_by_status": _group(con, "SELECT status, count(*) c FROM social_posts GROUP BY status ORDER BY c DESC LIMIT 8"),
        }


def build_live_agent_context(cfg: BusinessConfig, role: str = "admin") -> str:
    """Builds rich real-time database context (social posts, Instagram/LinkedIn metrics, CRM, quotes, CRO, content) for AI Voice/Chat agents."""
    summary = get_summary(cfg, role=role)
    sections = [f"KPI SUMMARY: {summary}"]

    def _fetch(con: sqlite3.Connection, sql: str, limit: int = 8) -> list[dict]:
        try:
            return [dict(r) for r in con.execute(sql, (limit,)).fetchall()]
        except sqlite3.OperationalError:
            return []

    with get_conn(cfg) as con:
        social_posts = _fetch(con, "SELECT platform, format, language, title, status, scheduled_at, impressions, copy FROM social_posts ORDER BY id DESC LIMIT ?", 15)
        if social_posts:
            sections.append(f"LATEST SOCIAL POSTS ({len(social_posts)}): {social_posts}")

        social_metrics = _fetch(con, "SELECT * FROM social_metrics ORDER BY id DESC LIMIT ?", 10)
        if social_metrics:
            sections.append(f"SOCIAL METRICS / INSTAGRAM & CHANNEL SNAPSHOTS ({len(social_metrics)}): {social_metrics}")

        content = _fetch(con, "SELECT title, content_type, status, scheduled_date, target_audience FROM content_pipeline ORDER BY id DESC LIMIT ?", 8)
        if content:
            sections.append(f"CONTENT PIPELINE: {content}")

        cro = _fetch(con, "SELECT name, page_url, funnel_stage, status, primary_metric FROM cro_experiments ORDER BY id DESC LIMIT ?", 6)
        if cro:
            sections.append(f"CRO EXPERIMENTS: {cro}")

        prospects = _fetch(con, "SELECT company, country, stage, contact_person, email, next_followup FROM prospects ORDER BY id DESC LIMIT ?", 10)
        if prospects:
            sections.append(f"LATEST PROSPECTS: {prospects}")

        interactions = _fetch(con, "SELECT channel, direction, subject, substr(body,1,160) as snippet, created_at FROM interactions ORDER BY id DESC LIMIT ?", 10)
        if interactions:
            sections.append(f"RECENT INTERACTIONS: {interactions}")

        quotes = _fetch(con, "SELECT * FROM proposals_quotes ORDER BY id DESC LIMIT ?", 6)
        if not quotes:
            quotes = _fetch(con, "SELECT * FROM quotes ORDER BY id DESC LIMIT ?", 6)
        if quotes:
            sections.append(f"QUOTES & PROPOSALS: {quotes}")

        intel = _fetch(con, "SELECT category, title, summary FROM market_intel ORDER BY id DESC LIMIT ?", 5)
        if intel:
            sections.append(f"MARKET INTEL: {intel}")

        learnings = _fetch(con, "SELECT category, status, finding, action_change, conversion_impact, created_at FROM marketing_learnings ORDER BY id DESC LIMIT ?", 10)
        if learnings:
            sections.append(f"VERIFIED MARKETING LEARNINGS & ACTIVE HYPOTHESES ({len(learnings)}): {learnings}")

        if role == "admin":
            sq = _fetch(con, "SELECT * FROM supplier_quotes ORDER BY id DESC LIMIT ?", 8)
            if sq:
                sections.append(f"INTERNAL SUPPLIER QUOTES (ADMIN ONLY): {sq}")
            fr = _fetch(con, "SELECT * FROM freight_rates ORDER BY id DESC LIMIT ?", 5)
            if fr:
                sections.append(f"FREIGHT RATES (ADMIN ONLY): {fr}")

    return "\n".join(sections)


def _table_columns(con, table: str) -> set[str]:
    if is_postgres_enabled():
        rows = con.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = current_schema() AND table_name = ?",
            (table,),
        ).fetchall()
        return {r["column_name"] for r in rows}
    rows = con.execute(f"PRAGMA table_info({table})").fetchall()
    return {r["name"] for r in rows}


def upsert_prospect(cfg: BusinessConfig, data: dict[str, Any]) -> dict[str, Any]:
    """Create a new prospect or update an existing one (by prospect_id or case-insensitive company match). Schema-adaptive across tenants."""
    from .config import assert_guardrails

    init_db(cfg)
    pid = data.get("prospect_id") or data.get("id")
    company = str(data.get("company") or "").strip()
    country = str(data.get("country") or "").strip()
    if not pid and not company:
        raise ValueError("Either 'company' or 'prospect_id' is required")

    check_text = " ".join(
        str(data.get(k) or "")
        for k in ("company", "country", "industry", "contact_person", "role_title", "email", "notes", "website")
    )
    assert_guardrails(cfg, check_text, country=country)

    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        cols = _table_columns(con, "prospects")
        # Map canonical fields to whichever column name exists in this tenant's schema
        mapped: dict[str, Any] = {}
        aliases = {
            "phone": ("phone", "phone_whatsapp"),
            "phone_whatsapp": ("phone_whatsapp", "phone"),
            "contact_person": ("contact_person", "contact_name"),
            "next_followup": ("next_followup", "next_follow_up"),
            "next_follow_up": ("next_follow_up", "next_followup"),
        }
        for k, v in data.items():
            if k in ("slug", "prospect_id", "id", "append_notes") or v is None:
                continue
            target = k if k in cols else next((a for a in aliases.get(k, ()) if a in cols), None)
            if target and str(v).strip() != "":
                mapped[target] = int(v) if target == "score" else str(v).strip()

        existing = None
        if pid:
            existing = con.execute("SELECT * FROM prospects WHERE id = ?", (int(pid),)).fetchone()
        if not existing and company:
            existing = con.execute("SELECT * FROM prospects WHERE lower(company) = lower(?)", (company,)).fetchone()

        if existing:
            ex = dict(existing)
            sets, vals = [], []
            for k, v in mapped.items():
                if k == "notes" and data.get("append_notes", True) and ex.get("notes"):
                    v = f"{ex['notes']} | {v}"
                sets.append(f"{k} = ?")
                vals.append(v)
            if "updated_at" in cols:
                sets.append("updated_at = ?")
                vals.append(ts)
            vals.append(ex["id"])
            con.execute(f"UPDATE prospects SET {', '.join(sets)} WHERE id = ?", vals)
            row = dict(con.execute("SELECT * FROM prospects WHERE id = ?", (ex["id"],)).fetchone())
            row["action"] = "updated"
            return row

        # Defaults for new insert
        if "company" in cols:
            mapped["company"] = company
        if "tier" in cols and "tier" not in mapped:
            mapped["tier"] = "B"
        if "score" in cols and "score" not in mapped:
            mapped["score"] = 60
        if "stage" in cols and "stage" not in mapped:
            mapped["stage"] = "New"
        if "updated_at" in cols:
            mapped["updated_at"] = ts
        if "created_at" in cols:
            mapped["created_at"] = ts

        col_list = list(mapped.keys())
        placeholders = ",".join("?" for _ in col_list)
        cur = con.execute(
            f"INSERT INTO prospects ({', '.join(col_list)}) VALUES ({placeholders})",
            [mapped[c] for c in col_list],
        )
        row = dict(con.execute("SELECT * FROM prospects WHERE id = ?", (cur.lastrowid,)).fetchone())
        row["action"] = "created"
        return row


def log_interaction_record(cfg: BusinessConfig, data: dict[str, Any], actor: str = "api") -> dict[str, Any]:
    """Log an inbound/outbound interaction (Instagram, WhatsApp, Facebook, Email, Call) and optionally update prospect stage."""
    from .config import assert_guardrails

    init_db(cfg)
    channel = str(data.get("channel") or "").strip()
    body = str(data.get("body") or "").strip()
    if not channel or not body:
        raise ValueError("Both 'channel' and 'body' are required")

    direction = str(data.get("direction") or "outbound").strip().lower()
    subject = str(data.get("subject") or "").strip()
    agent_model = str(data.get("agent_model") or actor).strip()
    assert_guardrails(cfg, f"{subject}\n{body}")

    ts = now_iso()
    pid = data.get("prospect_id")
    company = str(data.get("company") or "").strip()
    new_stage = str(data.get("new_stage") or "").strip()
    next_followup = str(data.get("next_followup") or "").strip()

    with get_conn(cfg, immediate=True) as con:
        icols = _table_columns(con, "interactions")
        pcols = _table_columns(con, "prospects")
        if not pid and company:
            found = con.execute("SELECT id FROM prospects WHERE lower(company) = lower(?)", (company,)).fetchone()
            if found:
                pid = int(found["id"])

        row_data = {
            "prospect_id": int(pid) if pid else None,
            "channel": channel,
            "direction": direction,
            "subject": subject,
            "body": body,
            "agent_model": agent_model,
            "created_at": ts,
        }
        use_cols = [c for c in row_data if c in icols]
        cur = con.execute(
            f"INSERT INTO interactions ({', '.join(use_cols)}) VALUES ({','.join('?' for _ in use_cols)})",
            [row_data[c] for c in use_cols],
        )
        if pid and (new_stage or next_followup):
            sets, vals = [], []
            if new_stage and "stage" in pcols:
                sets.append("stage = ?")
                vals.append(new_stage)
            fu_col = "next_followup" if "next_followup" in pcols else ("next_follow_up" if "next_follow_up" in pcols else None)
            if next_followup and fu_col:
                sets.append(f"{fu_col} = ?")
                vals.append(next_followup)
            if "updated_at" in pcols:
                sets.append("updated_at = ?")
                vals.append(ts)
            if sets:
                vals.append(int(pid))
                con.execute(f"UPDATE prospects SET {', '.join(sets)} WHERE id = ?", vals)
        row = dict(con.execute("SELECT * FROM interactions WHERE id = ?", (cur.lastrowid,)).fetchone())
    return row
