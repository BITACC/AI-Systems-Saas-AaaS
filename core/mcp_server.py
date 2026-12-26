"""
Model Context Protocol (MCP — JSON-RPC 2.0) server for SPG Multi-Business AI Growth AaaS.

Supports two transports with identical 3-tier RBAC, tenant-scope isolation, and guardrails:
  1. Streamable HTTP: mounted at POST /mcp in core/server.py (auth via Authorization: Bearer or X-Growth-Token)
  2. Local Stdio:     python -m core.mcp_server (uses GROWTH_MCP_TOKEN or GROWTH_ADMIN_TOKEN from .env)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from typing import Any

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

from .aaas_runtime import (
    ActorContext,
    ReconciliationRequired,
    approve_and_execute,
    get_usage_summary,
    list_external_events,
    list_proposals,
    propose_action,
    report_external_activity,
)
from .config import list_businesses, load_business
from .db import get_conn, get_summary, init_db, log_interaction_record, upsert_prospect
from .seo_engine import find_gsc_quick_wins

PROTOCOL_VERSION = "2025-03-26"
SERVER_INFO = {"name": "spg-growth-aaas", "version": "3.0.0"}

ALLOWED_COLLAB_TABLES = {
    "seo_audits", "gsc_metrics", "cro_experiments", "content_pipeline",
    "social_posts", "prospects", "interactions", "proposals_quotes", "market_intel",
    "quotes", "social_metrics", "agent_proposals", "external_events", "marketing_learnings",
}
ALLOWED_ADMIN_TABLES = ALLOWED_COLLAB_TABLES | {
    "suppliers_internal", "freight_rates", "suppliers", "supplier_quotes",
}

MCP_TOOLS = [
    {
        "name": "list_businesses",
        "description": "List organizations visible to the authenticated account.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "get_business_summary",
        "description": "Get 6-pillar KPI counts, open SEO/GEO tasks, active CRO experiments, and pending approvals for an organization.",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string", "description": "Business slug (e.g. spg, golden_leopard)"}},
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "query_table",
        "description": "Read rows from an authorized growth table (CRM prospects, interactions, SEO audits, content, social, market intel, or Admin-only supplier/freight tables).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "table": {"type": "string"},
                "search": {"type": "string", "description": "Optional case-insensitive substring filter"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 25},
            },
            "required": ["slug", "table"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_gsc_quick_wins",
        "description": "Return striking-distance Google Search Console quick wins (position 4-15, low CTR) for an organization.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 15},
            },
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_agent_usage",
        "description": "Get today's AI spend, remaining daily spend cap, token count, and call count for an organization.",
        "inputSchema": {
            "type": "object",
            "properties": {"slug": {"type": "string"}},
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_agent_proposals",
        "description": "List human-in-the-loop Approval Inbox proposals for an organization.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
            },
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "propose_external_action",
        "description": "Queue a governed external action (e.g. queue_social_post, log_outreach_email) into the Approval Inbox with idempotency key and server-side guardrails. For videos/images, pass a downloadable link/URL in payload.asset_path (never upload binary media).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "tool_name": {"type": "string"},
                "summary": {"type": "string"},
                "idempotency_key": {"type": "string"},
                "payload": {"type": "object"},
            },
            "required": ["slug", "tool_name", "idempotency_key", "payload"],
            "additionalProperties": False,
        },
    },
    {
        "name": "approve_agent_proposal",
        "description": "Admin-only: atomically approve and execute a pending proposal bound to its exact expected_payload_hash.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "proposal_id": {"type": "integer"},
                "expected_payload_hash": {"type": "string"},
            },
            "required": ["slug", "proposal_id", "expected_payload_hash"],
            "additionalProperties": False,
        },
    },
    {
        "name": "report_external_activity",
        "description": "Default MCP reporting tool for external systems/agents (e.g. Muse) to inform Growth of completed work. Idempotent by (source, idempotency_key), enforces guardrails, and auto-routes known event_types (social_post_published, social_post_created, content_created, content_published, interaction_logged, market_intel, seo_audit_logged, cro_experiment_logged) into native Growth tables. For videos/images, pass a downloadable link/URL in payload.asset_path or payload.url (never upload binary media).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string", "description": "Target business slug (e.g. spg, golden_leopard)"},
                "source": {"type": "string", "description": "Reporting system name (e.g. muse)", "default": "muse"},
                "event_type": {"type": "string", "description": "Event type (e.g. social_post_published, content_created, interaction_logged, market_intel, activity)"},
                "title": {"type": "string", "description": "Short headline for the completed work"},
                "summary": {"type": "string", "description": "Human-readable description of what was done"},
                "idempotency_key": {"type": "string", "description": "Unique key per completed action to prevent duplicates on retry"},
                "payload": {"type": "object", "description": "Structured metadata (e.g. platform, copy, url, prospect_id, category)"},
                "auto_route": {"type": "boolean", "description": "When true (default), also inserts into matching native Growth tables", "default": True},
            },
            "required": ["slug", "event_type", "summary", "idempotency_key"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_external_events",
        "description": "List completed activities reported to Growth by external systems/agents (e.g. Muse).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "source": {"type": "string", "description": "Optional source filter (e.g. muse)"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 25},
            },
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "upsert_prospect",
        "description": "Create a new CRM prospect or update an existing one (matches by prospect_id or case-insensitive company name to prevent duplicates). Enforces business guardrails.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "prospect_id": {"type": "integer", "description": "Existing prospect ID to update (optional)"},
                "company": {"type": "string"},
                "country": {"type": "string"},
                "industry": {"type": "string"},
                "contact_person": {"type": "string"},
                "role_title": {"type": "string"},
                "email": {"type": "string"},
                "phone": {"type": "string"},
                "website": {"type": "string"},
                "linkedin_url": {"type": "string"},
                "tier": {"type": "string", "description": "A, B, or C"},
                "score": {"type": "integer"},
                "stage": {"type": "string", "description": "New, Contacted, Replied, Responded, Quoted, etc."},
                "next_followup": {"type": "string", "description": "YYYY-MM-DD"},
                "notes": {"type": "string"},
            },
            "required": ["slug"],
            "additionalProperties": False,
        },
    },
    {
        "name": "log_interaction",
        "description": "Log an Instagram DM, WhatsApp, Facebook, Email, or Call interaction into the CRM, linked by prospect_id or company name, with optional stage/follow-up update.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "slug": {"type": "string"},
                "prospect_id": {"type": "integer"},
                "company": {"type": "string", "description": "Optional company name lookup if prospect_id is omitted"},
                "channel": {"type": "string", "description": "Instagram DM, WhatsApp Web, Facebook Messenger, Email, Call, etc."},
                "direction": {"type": "string", "description": "outbound or inbound", "default": "outbound"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
                "agent_model": {"type": "string", "default": "muse"},
                "new_stage": {"type": "string", "description": "Optional stage update for the linked prospect"},
                "next_followup": {"type": "string", "description": "Optional YYYY-MM-DD follow-up date"},
            },
            "required": ["slug", "channel", "body"],
            "additionalProperties": False,
        },
    },
]


def _check_scope(scope: str, slug: str) -> None:
    if scope != "*" and scope != slug:
        raise PermissionError(f"Account is restricted to business '{scope}', cannot access '{slug}'")


def _execute_tool(name: str, args: dict[str, Any], role: str, scope: str) -> Any:
    if name == "list_businesses":
        slugs = [s for s in list_businesses() if scope == "*" or s == scope]
        return {
            "role": role,
            "scope": scope,
            "businesses": [
                {"slug": (c := load_business(s)).slug, "name": c.name, "business_model": c.business_model, "website": c.website}
                for s in slugs
            ],
        }

    slug = str(args.get("slug") or "").strip()
    if not slug:
        raise ValueError("Missing required argument: slug")
    _check_scope(scope, slug)
    cfg = load_business(slug)
    init_db(cfg)

    if name == "get_business_summary":
        return get_summary(cfg, role=role)

    if name == "query_table":
        table = str(args.get("table") or "").strip()
        allowed = ALLOWED_ADMIN_TABLES if role == "admin" else ALLOWED_COLLAB_TABLES
        if table not in allowed:
            raise PermissionError(f"Table '{table}' is restricted for role '{role}'")
        limit = max(1, min(200, int(args.get("limit", 25))))
        search = str(args.get("search") or "").strip().lower()
        with get_conn(cfg) as con:
            rows = [dict(r) for r in con.execute(f"SELECT * FROM {table} ORDER BY id DESC LIMIT ?", (limit * 4 if search else limit,)).fetchall()]
        if search:
            rows = [r for r in rows if any(search in str(v or "").lower() for v in r.values())][:limit]
        return {"business": slug, "table": table, "count": len(rows), "rows": rows}

    if name == "get_gsc_quick_wins":
        limit = max(1, min(50, int(args.get("limit", 15))))
        return {"business": slug, "quick_wins": find_gsc_quick_wins(cfg, limit=limit)}

    if name == "get_agent_usage":
        return get_usage_summary(cfg)

    if name == "list_agent_proposals":
        limit = max(1, min(100, int(args.get("limit", 25))))
        rows = list_proposals(cfg, limit=limit)
        return {"business": slug, "count": len(rows), "rows": rows}

    if name == "propose_external_action":
        ctx = ActorContext(tenant_id=slug, actor_id=f"mcp-{role}", role=role)
        return propose_action(
            cfg,
            ctx,
            tool_name=str(args["tool_name"]),
            payload=dict(args["payload"]),
            idempotency_key=str(args["idempotency_key"]),
            summary=str(args.get("summary") or args["tool_name"]),
        )

    if name == "approve_agent_proposal":
        ctx = ActorContext(tenant_id=slug, actor_id=f"mcp-{role}", role=role)
        return approve_and_execute(
            cfg,
            ctx,
            proposal_id=int(args["proposal_id"]),
            expected_payload_hash=str(args["expected_payload_hash"]),
        )

    if name == "report_external_activity":
        ctx = ActorContext(tenant_id=slug, actor_id=f"mcp-{role}", role=role)
        return report_external_activity(
            cfg,
            ctx,
            source=str(args.get("source") or "muse"),
            event_type=str(args["event_type"]),
            summary=str(args["summary"]),
            idempotency_key=str(args["idempotency_key"]),
            title=str(args.get("title") or ""),
            payload=dict(args.get("payload") or {}),
            auto_route=bool(args.get("auto_route", True)),
        )

    if name == "list_external_events":
        limit = max(1, min(100, int(args.get("limit", 25))))
        source = str(args.get("source") or "")
        rows = list_external_events(cfg, limit=limit, source=source)
        return {"business": slug, "count": len(rows), "rows": rows}

    if name == "upsert_prospect":
        return upsert_prospect(cfg, args)

    if name == "log_interaction":
        return log_interaction_record(cfg, args, actor=f"mcp:{args.get('agent_model') or role}")

    raise KeyError(f"Unknown MCP tool: {name}")


def handle_mcp_request(msg: dict[str, Any], role: str, scope: str) -> dict[str, Any] | None:
    """Processes one MCP JSON-RPC 2.0 request and returns the JSON-RPC response (or None for notifications)."""
    req_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}

    # Notifications have no id and expect no response body
    if req_id is None and method.startswith("notifications/"):
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments") or {}
        try:
            data = _execute_tool(tool_name, arguments, role=role, scope=scope)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, indent=2, default=str)}],
                    "isError": False,
                },
            }
        except (PermissionError, ValueError, KeyError, FileNotFoundError, ReconciliationRequired) as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def _run_stdio() -> None:
    """Local stdio MCP transport for Claude Desktop / Cursor / Antigravity."""
    from .server import resolve_auth

    token = os.getenv("GROWTH_MCP_TOKEN", "").strip() or os.getenv("GROWTH_ADMIN_TOKEN", "").strip()
    role, scope = resolve_auth(token, None)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            resp = handle_mcp_request(msg, role=role, scope=scope)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    _run_stdio()
