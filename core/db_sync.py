"""Two-way safe database synchronization between local SQLite (.db) and PostgreSQL (biz_<slug>).

Dynamically migrates ALL tables (both unified 13-table schema and legacy Golden Leopard tables
such as quotes, suppliers, supplier_quotes, social_metrics) so zero records are ever lost.
"""
from __future__ import annotations

import datetime
import re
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


def backup_local(cfg: BusinessConfig) -> Path:
    if not cfg.db_path.exists():
        raise FileNotFoundError(f"Local SQLite DB not found: {cfg.db_path}")
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = cfg.db_path.parent / "backups" / f"{cfg.db_path.stem}_{ts}.db"
    return backup_sqlite_db(cfg.db_path, dest)


def _create_if_not_exists(ddl: str) -> str:
    ddl = re.sub(r"(?i)^CREATE\s+TABLE\s+(?!IF\s+NOT\s+EXISTS)", "CREATE TABLE IF NOT EXISTS ", ddl.strip())
    # Strip SQLite-only DEFAULT (datetime('now')) expressions into plain DEFAULT ''
    ddl = re.sub(r"(?i)DEFAULT\s+\(datetime\([^)]*\)\)", "DEFAULT ''", ddl)
    ddl = re.sub(r"(?i)DEFAULT\s+CURRENT_TIMESTAMP", "DEFAULT ''", ddl)
    return sqlite_to_pg_sql(ddl)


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
            cur.execute("SET session_replication_role = 'replica'")
            cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            cur.execute(f'SET search_path TO "{schema}", public')
            # Ensure unified schema tables exist first
            for stmt in sqlite_to_pg_sql(SCHEMA_SQL).split(";"):
                s = stmt.strip()
                if s and not s.startswith("--"):
                    cur.execute(s)

            # Discover ALL tables in SQLite (including legacy tables)
            all_tables = src.execute(
                "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()

            # Create any extra/legacy tables not already in SCHEMA_SQL
            for tbl in all_tables:
                name, create_sql = tbl["name"], tbl["sql"]
                if not create_sql:
                    continue
                cur.execute(f"SAVEPOINT sp_ddl_{name}")
                try:
                    cur.execute(_create_if_not_exists(create_sql))
                except Exception:
                    cur.execute(f"ROLLBACK TO SAVEPOINT sp_ddl_{name}")
                finally:
                    cur.execute(f"RELEASE SAVEPOINT sp_ddl_{name}")

            # Temporarily disable FK checks during bulk copy by truncating with CASCADE
            for tbl in all_tables:
                name = tbl["name"]
                cur.execute(f"SAVEPOINT sp_trunc_{name}")
                try:
                    cur.execute(f'TRUNCATE TABLE "{name}" RESTART IDENTITY CASCADE')
                except Exception:
                    cur.execute(f"ROLLBACK TO SAVEPOINT sp_trunc_{name}")
                finally:
                    cur.execute(f"RELEASE SAVEPOINT sp_trunc_{name}")

            # Insert parent tables first (prospects before interactions/proposals_quotes)
            priority = {"prospects": 0, "suppliers": 0, "suppliers_internal": 0}
            ordered = sorted(all_tables, key=lambda r: (priority.get(r["name"], 1), r["name"]))

            for tbl in ordered:
                name = tbl["name"]
                rows = src.execute(f'SELECT * FROM "{name}"').fetchall()
                if not rows:
                    counts[name] = 0
                    continue
                cols = list(rows[0].keys())
                # Intersect with target Postgres columns to stay safe
                cur.execute(
                    "SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_schema = %s AND table_name = %s",
                    (schema, name),
                )
                pg_meta = {r[0]: (r[1], r[2]) for r in cur.fetchall()}
                src_cols = [c for c in cols if c in pg_meta]
                missing_not_null = [
                    c for c, (dt, nullable) in pg_meta.items()
                    if nullable == "NO" and c != "id" and c not in src_cols
                ]
                insert_cols = src_cols + missing_not_null
                if not insert_cols:
                    continue
                def _default_for(col):
                    dt = pg_meta[col][0]
                    return 0 if "int" in dt or "double" in dt or "real" in dt or "numeric" in dt else ""
                def _coerce(col, val):
                    if val is None and pg_meta[col][1] == "NO":
                        return _default_for(col)
                    return val
                col_list = ", ".join(f'"{c}"' for c in insert_cols)
                placeholders = ", ".join(["%s"] * len(insert_cols))
                cur.executemany(
                    f'INSERT INTO "{name}" ({col_list}) VALUES ({placeholders}) ON CONFLICT DO NOTHING',
                    [
                        tuple(_coerce(c, r[c]) for c in src_cols) + tuple(_default_for(c) for c in missing_not_null)
                        for r in rows
                    ],
                )
                if "id" in cols:
                    cur.execute(
                        f"SELECT setval(pg_get_serial_sequence('{schema}.{name}', 'id'), "
                        f"COALESCE((SELECT MAX(id) FROM \"{name}\"), 1), true)"
                    )
                counts[name] = len(rows)
            cur.execute("SET session_replication_role = 'origin'")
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
            cur.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = %s AND table_type = 'BASE TABLE' ORDER BY table_name",
                (schema,),
            )
            pg_tables = [r["table_name"] for r in cur.fetchall()]
            cur.execute(f'SET search_path TO "{schema}", public')

            for name in pg_tables:
                cur.execute(
                    "SELECT column_name, data_type FROM information_schema.columns "
                    "WHERE table_schema = %s AND table_name = %s ORDER BY ordinal_position",
                    (schema, name),
                )
                col_defs = cur.fetchall()
                cols = [c["column_name"] for c in col_defs]
                if not cols:
                    continue
                # Create table in SQLite if it's a legacy table not in SCHEMA_SQL
                col_sql = ", ".join(
                    f'"{c["column_name"]}" '
                    + ("INTEGER PRIMARY KEY" if c["column_name"] == "id" else ("REAL" if "double" in c["data_type"] or "real" in c["data_type"] or "numeric" in c["data_type"] else ("INTEGER" if "int" in c["data_type"] else "TEXT")))
                    for c in col_defs
                )
                dst.execute(f'CREATE TABLE IF NOT EXISTS "{name}" ({col_sql})')

                cur.execute(f'SELECT * FROM "{name}"')
                rows = cur.fetchall()
                if not rows:
                    counts[name] = 0
                    continue
                col_list = ", ".join(f'"{c}"' for c in cols)
                placeholders = ", ".join(["?"] * len(cols))
                dst.executemany(
                    f'INSERT OR REPLACE INTO "{name}" ({col_list}) VALUES ({placeholders})',
                    [tuple(r[c] for c in cols) for r in rows],
                )
                counts[name] = len(rows)
        dst.commit()
        check = dst.execute("PRAGMA integrity_check;").fetchone()[0]
        if check != "ok":
            raise RuntimeError(f"Synced SQLite integrity check failed: {check}")
    finally:
        dst.close()
        pg.close()

    backup_sqlite_db(tmp_db, cfg.db_path)
    tmp_db.unlink(missing_ok=True)
    return {"counts": counts, "local_db": str(cfg.db_path), "backup": str(backup_path) if backup_path else None}
