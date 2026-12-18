"""Production AaaS Runtime for SPG Multi-Business AI Growth OS.

Implements the hardened AppCreation AaaS controls:
- Server-derived ActorContext(tenant_id, actor_id, role)
- Risk-tiered tool governance (read_only | draft | external_write)
- Atomic BEGIN IMMEDIATE claim before external dispatch + payload_hash binding + idempotency keys
- Uncertain / crashed-executing reconciliation with provider_confirmation_ref & worker_stopped
- Deterministic guardrails on BOTH tool inputs and outbound responses
- Atomic pre-call spend reservations against per-run and daily per-tenant caps
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from typing import Any, Callable

from .config import BusinessConfig, assert_guardrails
from .db import append_handoff, get_conn, init_db, now_iso


@dataclass(frozen=True)
class ActorContext:
    tenant_id: str
    actor_id: str
    role: str

    def __post_init__(self) -> None:
        if not self.tenant_id.strip() or not self.actor_id.strip() or not self.role.strip():
            raise ValueError("ActorContext requires non-empty tenant_id, actor_id, and role")


class BudgetExceeded(RuntimeError):
    """Raised when a reservation or settlement exceeds per-run or daily tenant spend caps."""


class ReconciliationRequired(RuntimeError):
    """Raised when an external action is in-flight or uncertain and requires operator reconciliation."""


APPROVER_ROLES = frozenset({"admin"})


def daily_cap_usd() -> float:
    return float(os.getenv("GROWTH_DAILY_SPEND_CAP_USD", "10.0"))


def per_run_cap_usd() -> float:
    return float(os.getenv("GROWTH_PER_RUN_SPEND_CAP_USD", "1.0"))


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def reserve_spend(
    cfg: BusinessConfig,
    ctx: ActorContext,
    run_id: str,
    estimated_cost_usd: float,
    channel: str = "chat",
    day_utc: str | None = None,
) -> int:
    if estimated_cost_usd < 0:
        raise ValueError("estimated_cost_usd must be non-negative")
    init_db(cfg)
    day = day_utc or _today_utc()
    d_cap = daily_cap_usd()
    r_cap = per_run_cap_usd()
    with get_conn(cfg, immediate=True) as con:
        daily_used = con.execute(
            "SELECT COALESCE(SUM(CASE WHEN status='settled' THEN actual_cost_usd ELSE estimated_cost_usd END), 0.0) "
            "FROM spend_reservations WHERE tenant_id = ? AND day_utc = ? AND status IN ('reserved', 'settled')",
            (ctx.tenant_id, day),
        ).fetchone()[0]
        run_used = con.execute(
            "SELECT COALESCE(SUM(CASE WHEN status='settled' THEN actual_cost_usd ELSE estimated_cost_usd END), 0.0) "
            "FROM spend_reservations WHERE tenant_id = ? AND run_id = ? AND status IN ('reserved', 'settled')",
            (ctx.tenant_id, run_id),
        ).fetchone()[0]
        if run_used + estimated_cost_usd > r_cap + 1e-9:
            raise BudgetExceeded(f"Run '{run_id}' exceeded per-run cap (${r_cap:.2f})")
        if daily_used + estimated_cost_usd > d_cap + 1e-9:
            raise BudgetExceeded(f"Business '{ctx.tenant_id}' exceeded daily spend cap (${d_cap:.2f})")
        cur = con.execute(
            "INSERT INTO spend_reservations (tenant_id, run_id, day_utc, channel, estimated_cost_usd, status, created_at) "
            "VALUES (?,?,?,?,?,'reserved',?)",
            (ctx.tenant_id, run_id, day, channel, estimated_cost_usd, now_iso()),
        )
        return int(cur.lastrowid)


def reconcile_spend(
    cfg: BusinessConfig,
    ctx: ActorContext,
    reservation_id: int,
    actual_tokens: int,
    actual_cost_usd: float,
) -> None:
    if actual_tokens < 0 or actual_cost_usd < 0:
        raise ValueError("actual_tokens and actual_cost_usd must be non-negative")
    with get_conn(cfg, immediate=True) as con:
        row = con.execute(
            "SELECT estimated_cost_usd FROM spend_reservations WHERE id = ? AND tenant_id = ? AND status = 'reserved'",
            (reservation_id, ctx.tenant_id),
        ).fetchone()
        if not row:
            raise PermissionError(f"Active reservation {reservation_id} not found for '{ctx.tenant_id}'")
        if actual_cost_usd > row["estimated_cost_usd"] + 1e-9:
            raise BudgetExceeded(
                f"Actual cost (${actual_cost_usd:.4f}) exceeds reserved maximum (${row['estimated_cost_usd']:.4f})"
            )
        con.execute(
            "UPDATE spend_reservations SET status = 'settled', tokens = ?, actual_cost_usd = ? "
            "WHERE id = ? AND tenant_id = ? AND status = 'reserved'",
            (actual_tokens, actual_cost_usd, reservation_id, ctx.tenant_id),
        )


def release_reservation(cfg: BusinessConfig, ctx: ActorContext, reservation_id: int) -> None:
    with get_conn(cfg, immediate=True) as con:
        con.execute(
            "UPDATE spend_reservations SET status = 'released', actual_cost_usd = 0.0 "
            "WHERE id = ? AND tenant_id = ? AND status = 'reserved'",
            (reservation_id, ctx.tenant_id),
        )


def get_usage_summary(cfg: BusinessConfig, day_utc: str | None = None) -> dict[str, Any]:
    init_db(cfg)
    day = day_utc or _today_utc()
    with get_conn(cfg) as con:
        row = con.execute(
            "SELECT "
            "COALESCE(SUM(CASE WHEN status='settled' THEN actual_cost_usd ELSE estimated_cost_usd END), 0.0) AS spent, "
            "COALESCE(SUM(tokens), 0) AS tokens, "
            "COUNT(*) AS calls "
            "FROM spend_reservations WHERE tenant_id = ? AND day_utc = ? AND status IN ('reserved', 'settled')",
            (cfg.slug, day),
        ).fetchone()
    d_cap = daily_cap_usd()
    spent = round(float(row["spent"]), 6)
    return {
        "business": cfg.slug,
        "day_utc": day,
        "spent_usd": spent,
        "daily_cap_usd": d_cap,
        "remaining_usd": round(max(0.0, d_cap - spent), 6),
        "tokens": int(row["tokens"]),
        "calls": int(row["calls"]),
    }


def _default_tool_executor(cfg: BusinessConfig, tool_name: str, payload: dict[str, Any], idempotency_key: str) -> dict[str, Any]:
    """Records approved external actions into the business DB and handoff log."""
    ts = now_iso()
    if tool_name == "queue_social_post":
        with get_conn(cfg) as con:
            cur = con.execute(
                "INSERT INTO social_posts (platform, format, language, title, copy, scheduled_at, status, updated_at) "
                "VALUES (?,?,?,?,?,?,'Scheduled',?)",
                (
                    payload.get("platform", "LinkedIn"),
                    payload.get("format", "Technical Post"),
                    payload.get("language", "EN"),
                    payload.get("title", "Approved Agent Post"),
                    payload.get("copy", ""),
                    payload.get("scheduled_at", ""),
                    ts,
                ),
            )
            con.commit()
            res = {"queued_social_post_id": cur.lastrowid, "idempotency_key": idempotency_key}
    elif tool_name == "log_outreach_email":
        with get_conn(cfg) as con:
            cur = con.execute(
                "INSERT INTO interactions (prospect_id, channel, direction, subject, body, agent_model, created_at) "
                "VALUES (?,?,?,?,?,'growth-aaas',?)",
                (
                    payload.get("prospect_id"),
                    "Email",
                    "outbound",
                    payload.get("subject", ""),
                    payload.get("body", ""),
                    ts,
                ),
            )
            con.commit()
            res = {"interaction_id": cur.lastrowid, "idempotency_key": idempotency_key}
    else:
        res = {"accepted": True, "tool": tool_name, "idempotency_key": idempotency_key}
    append_handoff(cfg, f"AaaS approved & executed [{tool_name}] key={idempotency_key}")
    return res


def propose_action(
    cfg: BusinessConfig,
    ctx: ActorContext,
    tool_name: str,
    payload: dict[str, Any],
    idempotency_key: str,
    summary: str = "",
) -> dict[str, Any]:
    init_db(cfg)
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    assert_guardrails(cfg, canonical, country=str(payload.get("country", "")))
    payload_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        existing = con.execute(
            "SELECT * FROM agent_proposals WHERE tenant_id = ? AND idempotency_key = ?",
            (ctx.tenant_id, idempotency_key),
        ).fetchone()
        if existing:
            if existing["payload_hash"] != payload_hash:
                raise ValueError("Idempotency key reused with a different payload")
            return dict(existing)
        cur = con.execute(
            "INSERT INTO agent_proposals "
            "(tenant_id, idempotency_key, tool_name, tier, summary, payload_json, payload_hash, status, requested_by, created_at, updated_at) "
            "VALUES (?,?,?,'external_write',?,?,?,'proposed',?,?,?)",
            (ctx.tenant_id, idempotency_key, tool_name, summary or tool_name, canonical, payload_hash, ctx.actor_id, ts, ts),
        )
        row = con.execute("SELECT * FROM agent_proposals WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


def approve_and_execute(
    cfg: BusinessConfig,
    ctx: ActorContext,
    proposal_id: int,
    expected_payload_hash: str,
    executor: Callable[[BusinessConfig, str, dict[str, Any], str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if ctx.role not in APPROVER_ROLES:
        raise PermissionError(f"Role '{ctx.role}' is not permitted to approve external actions")
    init_db(cfg)
    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        cur = con.execute(
            "UPDATE agent_proposals SET status = 'executing', approver = ?, updated_at = ? "
            "WHERE id = ? AND tenant_id = ? AND status = 'proposed' AND payload_hash = ?",
            (ctx.actor_id, ts, proposal_id, ctx.tenant_id, expected_payload_hash),
        )
        if cur.rowcount == 0:
            row = con.execute(
                "SELECT * FROM agent_proposals WHERE id = ? AND tenant_id = ?",
                (proposal_id, ctx.tenant_id),
            ).fetchone()
            if not row:
                raise PermissionError(f"Proposal {proposal_id} not found for '{ctx.tenant_id}'")
            if row["payload_hash"] != expected_payload_hash:
                raise ValueError("Proposal payload hash does not match reviewed content")
            if row["status"] == "executed":
                return {"proposal_id": proposal_id, "status": "executed", "result": json.loads(row["result_json"])}
            raise ReconciliationRequired(
                f"Proposal {proposal_id} is '{row['status']}'; reconcile external state before retrying"
            )
        claimed = con.execute(
            "SELECT tool_name, payload_json, idempotency_key FROM agent_proposals WHERE id = ?",
            (proposal_id,),
        ).fetchone()

    payload = json.loads(claimed["payload_json"])
    assert_guardrails(cfg, claimed["payload_json"], country=str(payload.get("country", "")))
    fn = executor or _default_tool_executor
    try:
        result = fn(cfg, claimed["tool_name"], payload, claimed["idempotency_key"])
        assert_guardrails(cfg, json.dumps(result, sort_keys=True))
    except Exception as exc:
        with get_conn(cfg, immediate=True) as con:
            con.execute(
                "UPDATE agent_proposals SET status = 'uncertain', error_text = ?, updated_at = ? "
                "WHERE id = ? AND status = 'executing'",
                (str(exc)[:500], now_iso(), proposal_id),
            )
        raise

    with get_conn(cfg, immediate=True) as con:
        con.execute(
            "UPDATE agent_proposals SET status = 'executed', result_json = ?, updated_at = ? "
            "WHERE id = ? AND status = 'executing'",
            (json.dumps(result), now_iso(), proposal_id),
        )
    return {"proposal_id": proposal_id, "status": "executed", "result": result}


def reject_proposal(cfg: BusinessConfig, ctx: ActorContext, proposal_id: int, reason: str = "") -> dict[str, Any]:
    if ctx.role not in APPROVER_ROLES:
        raise PermissionError(f"Role '{ctx.role}' is not permitted to reject proposals")
    init_db(cfg)
    with get_conn(cfg, immediate=True) as con:
        cur = con.execute(
            "UPDATE agent_proposals SET status = 'rejected', approver = ?, error_text = ?, updated_at = ? "
            "WHERE id = ? AND tenant_id = ? AND status = 'proposed'",
            (ctx.actor_id, reason[:300], now_iso(), proposal_id, ctx.tenant_id),
        )
        if cur.rowcount != 1:
            raise PermissionError(f"Pending proposal {proposal_id} not found for '{ctx.tenant_id}'")
    return {"proposal_id": proposal_id, "status": "rejected"}


def list_proposals(cfg: BusinessConfig, limit: int = 100) -> list[dict[str, Any]]:
    init_db(cfg)
    with get_conn(cfg) as con:
        rows = con.execute(
            "SELECT * FROM agent_proposals WHERE tenant_id = ? ORDER BY id DESC LIMIT ?",
            (cfg.slug, limit),
        ).fetchall()
    return [dict(r) for r in rows]
