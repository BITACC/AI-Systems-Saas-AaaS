"""Two-way safe database synchronization between local SQLite (.db) and PostgreSQL (biz_<slug>).

Ensures the local SQLite .db file always remains up-to-date and integrity-checked:
- backup_local(cfg): Creates a timestamped online WAL backup in businesses/<slug>/data/backups/
- sync_sqlite_to_postgres(cfg): Copies all unified tables from local SQLite -> PostgreSQL biz_<slug>
- sync_postgres_to_sqlite(cfg): Snapshots PostgreSQL biz_<slug> into a temp SQLite DB, verifies
  PRAGMA integrity_check == 'ok', backs up the previous local .db, and atomically replaces it.
"""
from __future__ import annotations

import datetime
import os
from pathlib import Path
import sqlite3
from typing import Any

from .config import BusinessConfig
from .db import (
    SCHEMA_SQL,
    backup_sqlite_db,
    database_url,
    is_postgres_enabled,
    pg_schema_name,
    sqlite_to_pg_sql,
)

SYNC_TABLES = [
    "seo_audits",
    "gsc_metrics",
    "cro_experiments",
    "content_pipeline",
    "social_posts",
    "prospects",
    "interactions",
    "proposals_quotes",
    "market_intel",
    "suppliers_internal",
    "freight_rates",
    "agent_proposals",
    "spend_reservations",
]


def backup_local(cfg: BusinessConfig) -> Path:
    if not cfg.db_path.exists():
        raise FileNotFoundError(f"Local SQLite DB not found: {cfg.db_path}")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = cfg.db_path.parent / "backups" / f"{cfg.db_path.stem}_{ts}.db"
    return backup_sqlite_db(cfg.db_path, dest)


def sync_sqlite_to_postgres(cfg: BusinessConfig) -> dict[str, int]:
    if not is_postgres_enabled():
        raise RuntimeError("DATABASE_URL is not configured for PostgreSQL.")
    if not cfg.db_path.exists():
        raise FileNotFoundError(f"Local SQLite DB not found: {cfg.db_path}")

    import psycopg

    schema = pg_schema_name(cfg.slug)
    counts: dict[str, int] = {}
    src = sqlite3.connect(cfg.db_path, timeout=15.0)
    src.row_factory = sqlite3.Row
    pg = psycopg.connect(database_url(), autocommit=False)
    try:
        with pg.cursor() as cur:
            cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            cur.execute(f'SET search_path TO "{schema}", public')
            for stmt in sqlite_to_pg_sql(SCHEMA_SQL).split(";"):
                s = stmt.strip()
                if s and not s.startswith("--"):
                    cur.execute(s)

            for table in SYNC_TABLES:
                try:
                    rows = src.execute(f"SELECT * FROM {table}").fetchall()
                except sqlite3.OperationalError:
                    continue
                cur.execute(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE")
                if not rows:
                    counts[table] = 0
                    continue
                cols = list(rows[0].keys())
                col_list = ", ".join(cols)
                placeholders = ", ".join(["%s"] * len(cols))
                cur.executemany(
                    f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
                    [tuple(r[c] for c in cols) for r in rows],
                )
                if "id" in cols:
                    cur.execute(
                        f"SELECT setval(pg_get_serial_sequence('{schema}.{table}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM {table}), 1), true)"
                    )
                counts[table] = len(rows)
        pg.commit()
    except Exception:
        pg.rollback()
        raise
    finally:
        pg.close()
        src.close()
    return counts


def sync_postgres_to_sqlite(cfg: BusinessConfig) -> dict[str, Any]:
    if not is_postgres_enabled():
        raise RuntimeError("DATABASE_URL is not configured for PostgreSQL.")

    import psycopg
    from psycopg.rows import dict_row

    schema = pg_schema_name(cfg.slug)
    backup_path = backup_local(cfg) if cfg.db_path.exists() else None
    tmp_db = cfg.db_path.with_suffix(".sync.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    counts: dict[str, int] = {}
    pg = psycopg.connect(database_url(), row_factory=dict_row)
    dst = sqlite3.connect(tmp_db, timeout=15.0)
    try:
        dst.execute("PRAGMA journal_mode=WAL;")
        dst.executescript(SCHEMA_SQL)
        with pg.cursor() as cur:
            cur.execute(f'SET search_path TO "{schema}", public')
            for table in SYNC_TABLES:
                try:
                    cur.execute(f"SELECT * FROM {table} ORDER BY id")
                    rows = cur.fetchall()
                except Exception:
                    pg.rollback()
                    cur.execute(f'SET search_path TO "{schema}", public')
                    continue
                if not rows:
                    counts[table] = 0
                    continue
                cols = list(rows[0].keys())
                col_list = ", ".join(cols)
                placeholders = ", ".join(["?"] * len(cols))
                dst.executemany(
                    f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
                    [tuple(r[c] for c in cols) for r in rows],
                )
                counts[table] = len(rows)
        dst.commit()
        check = dst.execute("PRAGMA integrity_check;").fetchone()[0]
        if check != "ok":
            raise RuntimeError(f"Synced SQLite integrity check failed: {check}")
    finally:
        dst.close()
        pg.close()

    # Atomically write verified snapshot into the live local .db file via online backup
    backup_sqlite_db(tmp_db, cfg.db_path)
    tmp_db.unlink(missing_ok=True)
    return {"counts": counts, "local_db": str(cfg.db_path), "backup": str(backup_path) if backup_path else None}
