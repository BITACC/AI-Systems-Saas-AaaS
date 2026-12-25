"""
Interactive Multi-Business AI Growth AaaS Platform & REST API (FastAPI).
- Hardened Security: fail-closed RBAC, HMAC-SHA256 signed session cookies, constant-time token checks,
  open-redirect protection, slug validation, sanitized atomic .env updates
- Observability: /health readiness contract, X-Request-ID tracing, structured logging
- AaaS Controls: Human-in-the-loop Approval Queue (proposed -> executing -> executed),
  deterministic input/output guardrails, atomic per-tenant daily & per-run spend reservations
"""
from __future__ import annotations

import errno
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import time
import uuid
import requests
from dotenv import load_dotenv
from fastapi import Cookie, FastAPI, File, Form, Header, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from pydantic import BaseModel
from .config import BusinessConfig, create_business, list_businesses, load_business, assert_guardrails

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
from .db import (
    build_live_agent_context,
    get_analytics,
    get_conn,
    get_summary,
    init_db,
    is_postgres_enabled,
    log_interaction_record,
    now_iso,
    upsert_prospect,
)
from .aaas_runtime import (
    ActorContext,
    BudgetExceeded,
    ReconciliationRequired,
    approve_and_execute,
    get_usage_summary,
    list_external_events,
    list_proposals,
    propose_action,
    reconcile_spend,
    reject_proposal,
    release_reservation,
    report_external_activity,
    reserve_spend,
)
from .ui_template import render_dashboard_html, render_login_html
from .seo_engine import find_gsc_quick_wins, add_seo_task
from .cro_engine import add_experiment
from .audit_runner import run_live_seo_audit
from .gsc_ga4_sync import sync_gsc_api, sync_ga4_api
from .mcp_server import handle_mcp_request
from .connectors import (
    delete_org_connector,
    get_org_connector_secret,
    list_org_connectors,
    save_org_connector,
    test_org_connector,
)
from .observer import send_telegram_alert

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [growth-web] %(message)s",
)
log = logging.getLogger("growth.server")

app = FastAPI(title="SPG Multi-Business AI Growth AaaS", version="3.0.0")

SESSION_TTL_SECONDS = 60 * 60 * 24 * 14


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    response.headers["X-Request-ID"] = req_id
    log.info("req_id=%s method=%s path=%s status=%s ms=%.1f", req_id, request.method, request.url.path, response.status_code, elapsed_ms)
    return response


class StatusUpdate(BaseModel):
    status: str


class NewSeoItem(BaseModel):
    category: str = "Technical"
    page_url: str
    issue: str
    recommendation: str
    impact: str = "High"


class NewCroItem(BaseModel):
    name: str
    page_url: str
    funnel_stage: str = "Hero/Hook"
    hypothesis: str
    change_summary: str
    primary_metric: str = "Conversion Rate (%)"


class NewContentItem(BaseModel):
    title: str
    content_type: str = "Technical Article"
    target_keyword: str = ""
    target_audience: str = ""
    cta_goal: str = ""


class ChatMessage(BaseModel):
    message: str


class ApiKeysUpdate(BaseModel):
    keys: dict[str, str]


class CollaboratorRemove(BaseModel):
    kind: str  # "web" or "telegram"
    index: int


class NewProposal(BaseModel):
    tool_name: str
    summary: str = ""
    payload: dict
    idempotency_key: str


class ProposalApprove(BaseModel):
    expected_payload_hash: str


class ProposalReject(BaseModel):
    reason: str = ""


class ExternalEventReport(BaseModel):
    source: str = "muse"
    event_type: str = "activity"
    title: str = ""
    summary: str
    idempotency_key: str
    payload: dict = {}
    auto_route: bool = True


class OrgConnectorPayload(BaseModel):
    fields: dict = {}


class ProspectUpsert(BaseModel):
    prospect_id: int | None = None
    company: str = ""
    country: str = ""
    industry: str = ""
    company_size: str = ""
    contact_person: str = ""
    role_title: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    website: str = ""
    tier: str = "B"
    score: int = 60
    stage: str = "New"
    next_followup: str = ""
    notes: str = ""
    append_notes: bool = True


class InteractionCreate(BaseModel):
    prospect_id: int | None = None
    company: str = ""
    channel: str
    direction: str = "outbound"
    subject: str = ""
    body: str
    agent_model: str = "web"
    new_stage: str = ""
    next_followup: str = ""


class NewOrganization(BaseModel):
    slug: str
    name: str
    business_model: str = "deeptech_consultancy_software"
    website: str = ""
    email: str = ""
    location: str = ""
    tone_of_voice: str = "Executive, concise, evidence-led"
    forbidden_public_terms: list[str] = []
    excluded_countries: list[str] = []
    initial_account_password: str = ""
    initial_account_role: str = "admin"  # "admin" (Org Admin) or "collaborator"


def _session_signing_key() -> bytes:
    secret = (
        os.getenv("GROWTH_SESSION_SECRET", "").strip()
        or os.getenv("GROWTH_ADMIN_TOKEN", "").strip()
        or os.getenv("GROWTH_COLLABORATOR_TOKEN", "").strip()
    )
    return hashlib.sha256(f"growth-aaas-session:{secret}".encode("utf-8")).digest()


def _sign_session(role: str, scope: str = "*") -> str:
    exp = int(time.time()) + SESSION_TTL_SECONDS
    body = f"{role}:{scope}:{exp}"
    sig = hmac.new(_session_signing_key(), body.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{body}:{sig}"


def _verify_session(cookie_value: str | None) -> tuple[str, str] | None:
    if not cookie_value:
        return None
    parts = cookie_value.split(":")
    if len(parts) != 4:
        return None
    role, scope, exp_str, sig = parts
    if role not in ("admin", "collaborator") or not scope:
        return None
    try:
        exp = int(exp_str)
    except ValueError:
        return None
    if exp < int(time.time()):
        return None
    expected = hmac.new(_session_signing_key(), f"{role}:{scope}:{exp}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return None
    return role, scope


def _safe_next_url(next_url: str | None) -> str:
    val = (next_url or "/").strip()
    if not val.startswith("/") or val.startswith("//") or "\\" in val or "\r" in val or "\n" in val:
        return "/"
    return val


def _is_https_request(request: Request) -> bool:
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "").lower()
    return proto == "https"


def _load_business_or_http(slug: str) -> BusinessConfig:
    try:
        return load_business(slug)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


def _parse_collab_entry(entry: str) -> tuple[str, str, str]:
    """Parses 'token' (global collab), 'token:slug' (tenant-locked collab), or 'token:slug:role'."""
    parts = [p.strip() for p in entry.split(":") if p.strip()]
    if len(parts) == 1:
        return parts[0], "*", "collaborator"
    if len(parts) == 2:
        return parts[0], parts[1], "collaborator"
    role = parts[2] if parts[2] in ("admin", "collaborator") else "collaborator"
    return parts[0], parts[1], role


def resolve_auth(token: str | None, cookie_token: str | None = None) -> tuple[str, str]:
    """Returns (role, scope) where scope is '*' (all businesses) or a single business slug."""
    admin_tok = os.getenv("GROWTH_ADMIN_TOKEN", "").strip()
    collab_raw = os.getenv("GROWTH_COLLABORATOR_TOKEN", "").strip()
    collab_entries = [_parse_collab_entry(t) for t in collab_raw.split(",") if t.strip()]
    if not admin_tok and not collab_entries:
        if os.getenv("GROWTH_ALLOW_UNAUTHENTICATED", "false").lower() == "true":
            return "admin", "*"
        raise HTTPException(
            status_code=503,
            detail="Authentication tokens are not configured on this server.",
        )

    cookie_auth = _verify_session(cookie_token)
    if cookie_auth and not token:
        return cookie_auth

    supplied = (token or "").strip()
    if supplied and admin_tok and hmac.compare_digest(supplied, admin_tok):
        return "admin", "*"
    if supplied:
        for tok, scope, role in collab_entries:
            if hmac.compare_digest(supplied, tok):
                return role, scope

    if cookie_auth:
        return cookie_auth
    raise HTTPException(status_code=401, detail="Invalid or missing access password")


def resolve_role(token: str | None, cookie_token: str | None = None) -> str:
    return resolve_auth(token, cookie_token)[0]


def require_tenant_access(token: str | None, cookie_token: str | None, slug: str) -> str:
    role, scope = resolve_auth(token, cookie_token)
    if scope != "*" and scope != slug:
        raise HTTPException(status_code=403, detail=f"Account is restricted to business '{scope}'")
    return role


def _actor(slug: str, role: str) -> ActorContext:
    return ActorContext(tenant_id=slug, actor_id=f"web-{role}", role=role)


@app.get("/health")
def health():
    slugs = list_businesses()
    db_checks = {}
    for s in slugs:
        try:
            cfg = load_business(s)
            init_db(cfg)
            with get_conn(cfg) as con:
                ok = con.execute("SELECT 1").fetchone()[0] == 1
                mode = "postgresql" if is_postgres_enabled() else con.execute("PRAGMA journal_mode;").fetchone()[0]
            db_checks[s] = {"ok": ok, "backend": "postgresql" if is_postgres_enabled() else "sqlite", "journal_mode": mode}
        except Exception as exc:
            db_checks[s] = {"ok": False, "error": str(exc)}
    healthy = all(v.get("ok") for v in db_checks.values())
    status_code = 200 if healthy else 503
    return Response(
        content=requests.compat.json.dumps({
            "status": "ok" if healthy else "degraded",
            "version": app.version,
            "businesses": len(slugs),
            "databases": db_checks,
        }),
        status_code=status_code,
        media_type="application/json",
    )


@app.post("/mcp")
async def mcp_endpoint(
    request: Request,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    bearer = None
    if authorization and authorization.lower().startswith("bearer "):
        bearer = authorization[7:].strip()
    role, scope = resolve_auth(bearer or x_growth_token, growth_session)
    try:
        payload = await request.json()
    except Exception:
        return Response(
            content=requests.compat.json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}),
            status_code=400,
            media_type="application/json",
        )
    if not isinstance(payload, dict):
        return Response(
            content=requests.compat.json.dumps({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}),
            status_code=400,
            media_type="application/json",
        )
    result = handle_mcp_request(payload, role=role, scope=scope)
    if result is None:
        return Response(status_code=202)
    return Response(content=requests.compat.json.dumps(result), status_code=200, media_type="application/json")


@app.post("/login")
def login(request: Request, password: str = Form(...), next_url: str = Form(default="/")):
    role, scope = resolve_auth(password)
    target = _safe_next_url(next_url)
    if scope != "*":
        target = f"/?business={scope}"
    resp = RedirectResponse(url=target, status_code=303)
    resp.set_cookie(
        key="growth_session",
        value=_sign_session(role, scope),
        httponly=True,
        secure=_is_https_request(request),
        samesite="lax",
        max_age=SESSION_TTL_SECONDS,
    )
    return resp


@app.get("/logout")
def logout():
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie("growth_session")
    return resp


@app.get("/api/businesses")
def api_businesses(x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role, scope = resolve_auth(x_growth_token, growth_session)
    slugs = [s for s in list_businesses() if scope == "*" or s == scope]
    return {
        "role": role,
        "scope": scope,
        "businesses": [
            {
                "slug": (c := load_business(s)).slug,
                "name": c.name,
                "business_model": c.business_model,
                "website": c.website,
                "active_modules": c.active_modules,
            }
            for s in slugs
        ],
    }


@app.get("/api/{slug}/summary")
def api_summary(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    return get_summary(cfg, role=role)


@app.get("/api/{slug}/analytics")
def api_analytics(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    return get_analytics(cfg)


@app.get("/api/{slug}/gsc/quick-wins")
def api_gsc_wins(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    return {"business": slug, "quick_wins": find_gsc_quick_wins(cfg, limit=30)}


@app.post("/api/{slug}/actions/run-seo-audit")
def api_run_audit(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    return run_live_seo_audit(cfg)


@app.post("/api/{slug}/actions/sync-gsc")
def api_sync_gsc(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Admin only")
    cfg = _load_business_or_http(slug)
    return {"gsc": sync_gsc_api(cfg), "ga4": sync_ga4_api(cfg)}


# --- AaaS Approval Queue & Usage Endpoints ---

@app.get("/api/{slug}/agent/usage")
def api_agent_usage(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    return get_usage_summary(cfg)


@app.get("/api/{slug}/events")
def api_list_events(
    slug: str,
    source: str = Query(default=""),
    limit: int = Query(default=100, le=500),
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    rows = list_external_events(cfg, limit=limit, source=source)
    return {"business": slug, "count": len(rows), "rows": rows}


@app.post("/api/{slug}/events")
def api_report_event(
    slug: str,
    body: ExternalEventReport,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    role = require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    try:
        return report_external_activity(
            cfg,
            ActorContext(tenant_id=slug, actor_id=f"webhook-{role}", role=role),
            source=body.source,
            event_type=body.event_type,
            summary=body.summary,
            idempotency_key=body.idempotency_key,
            title=body.title,
            payload=body.payload,
            auto_route=body.auto_route,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/api/admin/connectors")
def api_connectors(x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role, scope = resolve_auth(x_growth_token, growth_session)
    is_super_admin = role == "admin" and scope == "*"
    status = {
        k: bool(os.getenv(k, "").strip())
        for k in ["OPENAI_API_KEY", "GEMINI_API_KEY", "YOUTUBE_API_KEY", "HIGGSFIELD_KEY_ID", *sorted(ALLOWED_ENV_KEYS)]
    }
    res = {
        "role": role,
        "scope": scope,
        "is_super_admin": is_super_admin,
        "status": status,
        "api_endpoint": "https://growth.predictim-globe.com",
        "mcp_endpoint": "https://growth.predictim-globe.com/mcp",
        "auth_header": "Authorization: Bearer <your-password> or X-Growth-Token: <your-password>",
    }
    if is_super_admin:
        web_list = [t.strip() for t in os.getenv("GROWTH_COLLABORATOR_TOKEN", "").split(",") if t.strip()]
        tg_list = [t.strip() for t in os.getenv("TELEGRAM_ALLOWED_CHAT_IDS", "").split(",") if t.strip()]
        res["web_collaborators"] = [f"{'*' * max(3, len(t) - 2)}{t[-2:]}" if len(t) > 2 else "***" for t in web_list]
        res["telegram_collaborators"] = tg_list
    return res


@app.get("/api/{slug}/connectors")
def api_list_org_connectors(
    slug: str,
    request: Request,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    base_url = str(request.base_url).rstrip("/")
    return {"business": slug, "role": role, "can_edit": role == "admin", "connectors": list_org_connectors(cfg, base_url=base_url)}


@app.post("/api/{slug}/connectors/{channel}")
def api_save_org_connector(
    slug: str,
    channel: str,
    body: OrgConnectorPayload,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Only Org Admin or Super-Admin can configure organization channels.")
    cfg = _load_business_or_http(slug)
    try:
        return save_org_connector(cfg, channel, body.fields, actor=f"{slug}:{role}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.delete("/api/{slug}/connectors/{channel}")
def api_delete_org_connector(
    slug: str,
    channel: str,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Only Org Admin or Super-Admin can disconnect organization channels.")
    cfg = _load_business_or_http(slug)
    try:
        return delete_org_connector(cfg, channel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/{slug}/connectors/{channel}/test")
def api_test_org_connector(
    slug: str,
    channel: str,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    if role != "admin":
        raise HTTPException(status_code=403, detail="Only Org Admin or Super-Admin can test organization channels.")
    cfg = _load_business_or_http(slug)
    try:
        return test_org_connector(cfg, channel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/webhooks/whatsapp/{slug}")
def webhook_whatsapp_verify(
    slug: str,
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
):
    cfg = _load_business_or_http(slug)
    org_wa = get_org_connector_secret(cfg, "whatsapp")
    expected = (org_wa.get("verify_token") or os.getenv("WHATSAPP_VERIFY_TOKEN") or "").strip()
    if hub_mode == "subscribe" and expected and hmac.compare_digest(hub_verify_token, expected):
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Invalid WhatsApp webhook verification token")


@app.post("/webhooks/whatsapp/{slug}")
async def webhook_whatsapp_inbound(slug: str, request: Request):
    """Strictly OBSERVE-ONLY Meta WhatsApp Cloud API webhook: logs inbound messages and alerts Telegram; NEVER auto-replies."""
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    logged = 0
    ts = now_iso()
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            val = change.get("value") or {}
            contacts = {c.get("wa_id"): (c.get("profile") or {}).get("name", "") for c in (val.get("contacts") or [])}
            for msg in val.get("messages") or []:
                mid = str(msg.get("id") or uuid.uuid4().hex)
                sender = str(msg.get("from") or "unknown")
                sender_name = contacts.get(sender, "")
                mtype = str(msg.get("type") or "text")
                body_text = (msg.get("text") or {}).get("body", "") if mtype == "text" else f"[{mtype} message]"
                idem = f"wa:{mid}"
                p_json = json.dumps({"from": sender, "name": sender_name, "type": mtype, "body": body_text[:400], "observe_only": True}, sort_keys=True)
                p_hash = hashlib.sha256(p_json.encode("utf-8")).hexdigest()
                with get_conn(cfg, immediate=True) as con:
                    exists = con.execute(
                        "SELECT id FROM external_events WHERE tenant_id = ? AND source = 'whatsapp-webhook' AND idempotency_key = ?",
                        (cfg.slug, idem),
                    ).fetchone()
                    if exists:
                        continue
                    cur = con.execute(
                        "INSERT INTO interactions (prospect_id, channel, direction, subject, body, agent_model, created_at) "
                        "VALUES (NULL, 'WhatsApp', 'inbound', ?, ?, 'whatsapp-webhook:observe-only', ?)",
                        (f"WhatsApp from {sender_name or sender}", f"From {sender} ({sender_name}): {body_text[:400]}", ts),
                    )
                    con.execute(
                        "INSERT INTO external_events (tenant_id, source, event_type, idempotency_key, title, summary, payload_json, payload_hash, linked_table, linked_row_id, reported_by, created_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (cfg.slug, "whatsapp-webhook", "inbound_whatsapp_observed", idem, f"WhatsApp from {sender_name or sender}", body_text[:300], p_json, p_hash, "interactions", cur.lastrowid, "webhook:observe-only", ts),
                    )
                logged += 1
                send_telegram_alert(
                    f"New WhatsApp Message (Observe-Only) — {cfg.name}\n"
                    f"From: {sender_name or sender} ({sender})\n"
                    f"Message: {body_text[:300]}\n\n"
                    "No auto-reply was sent. Review before replying.",
                    cfg=cfg,
                )
    return {"status": "ok", "logged": logged, "mode": "observe_only"}


@app.post("/webhooks/phone/{slug}")
async def webhook_phone_inbound(slug: str, request: Request):
    """Strictly OBSERVE-ONLY Twilio/Telnyx inbound call & SMS webhook: logs event and alerts Telegram; NEVER auto-replies."""
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    ctype = (request.headers.get("content-type") or "").lower()
    if "application/json" in ctype:
        data = await request.json()
    else:
        form = await request.form()
        data = dict(form)
    caller = str(data.get("From") or data.get("from") or "unknown")
    called = str(data.get("To") or data.get("to") or "")
    sms_body = str(data.get("Body") or data.get("text") or "")
    call_sid = str(data.get("CallSid") or data.get("MessageSid") or data.get("id") or uuid.uuid4().hex)
    kind = "SMS" if sms_body else "Call"
    ts = now_iso()
    idem = f"phone:{call_sid}"
    p_json = json.dumps({"kind": kind, "from": caller, "to": called, "body": sms_body[:400], "observe_only": True}, sort_keys=True)
    p_hash = hashlib.sha256(p_json.encode("utf-8")).hexdigest()
    with get_conn(cfg, immediate=True) as con:
        exists = con.execute(
            "SELECT id FROM external_events WHERE tenant_id = ? AND source = 'phone-webhook' AND idempotency_key = ?",
            (cfg.slug, idem),
        ).fetchone()
        if not exists:
            cur = con.execute(
                "INSERT INTO interactions (prospect_id, channel, direction, subject, body, agent_model, created_at) "
                "VALUES (NULL, ?, 'inbound', ?, ?, 'phone-webhook:observe-only', ?)",
                (f"Phone-{kind}", f"Inbound {kind} from {caller}", sms_body[:400] or f"Inbound call from {caller} to {called}", ts),
            )
            con.execute(
                "INSERT INTO external_events (tenant_id, source, event_type, idempotency_key, title, summary, payload_json, payload_hash, linked_table, linked_row_id, reported_by, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (cfg.slug, "phone-webhook", f"inbound_{kind.lower()}_observed", idem, f"Inbound {kind} from {caller}", sms_body[:300] or f"Call from {caller}", p_json, p_hash, "interactions", cur.lastrowid, "webhook:observe-only", ts),
            )
            send_telegram_alert(
                f"Inbound {kind} (Observe-Only) — {cfg.name}\n"
                f"From: {caller}\n"
                f"{('Message: ' + sms_body[:300]) if sms_body else 'Incoming phone call logged.'}\n\n"
                "No auto-reply was sent.",
                cfg=cfg,
            )
    if "application/json" in ctype:
        return {"status": "ok", "kind": kind, "mode": "observe_only"}
    return Response(content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>', media_type="application/xml")


@app.get("/api/{slug}/agent/proposals")
def api_list_proposals(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    rows = list_proposals(cfg)
    return {"business": slug, "role": role, "count": len(rows), "rows": rows}


@app.post("/api/{slug}/agent/proposals")
def api_create_proposal(slug: str, body: NewProposal, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    try:
        row = propose_action(cfg, _actor(slug, role), body.tool_name, body.payload, body.idempotency_key, body.summary)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return row


@app.post("/api/{slug}/agent/proposals/{proposal_id}/approve")
def api_approve_proposal(
    slug: str,
    proposal_id: int,
    body: ProposalApprove,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    try:
        return approve_and_execute(cfg, _actor(slug, role), proposal_id, body.expected_payload_hash)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ReconciliationRequired as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/{slug}/agent/proposals/{proposal_id}/reject")
def api_reject_proposal(
    slug: str,
    proposal_id: int,
    body: ProposalReject,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    try:
        return reject_proposal(cfg, _actor(slug, role), proposal_id, body.reason)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))


@app.post("/api/{slug}/chat")
def api_chat(slug: str, body: ChatMessage, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        return {"reply": "Set OPENAI_API_KEY in .env to enable live AI Growth Agent chat."}
    ctx = _actor(slug, role)
    try:
        res_id = reserve_spend(cfg, ctx, run_id=f"chat-{uuid.uuid4().hex[:8]}", estimated_cost_usd=0.02, channel="chat")
    except BudgetExceeded as exc:
        raise HTTPException(status_code=429, detail=str(exc))

    live_ctx = build_live_agent_context(cfg, role=role)
    wins = find_gsc_quick_wins(cfg, limit=5)
    sys_prompt = (
        f"You are the dedicated AI Growth Agent for {cfg.name} ({cfg.business_model}, {cfg.website}). "
        f"Role of current user: {role}. Tone: {cfg.tone_of_voice}. "
        f"Forbidden public terms: {cfg.forbidden_public_terms}. Excluded countries: {cfg.excluded_countries}. "
        f"Live Database Records:\n{live_ctx}\nTop GSC quick wins: {wins}\n"
        f"Answer directly using the actual records above (including social posts, Instagram/LinkedIn metrics, prospects, interactions, quotes). "
        f"If role != 'admin', NEVER reveal internal supplier names, factory costs, or margins. Be concise and actionable."
    )
    try:
        r = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": body.message},
                ],
                "temperature": 0.3,
            },
            timeout=30,
        )
    except Exception:
        release_reservation(cfg, ctx, res_id)
        raise HTTPException(status_code=502, detail="Upstream LLM request failed")

    if r.status_code != 200:
        release_reservation(cfg, ctx, res_id)
        return {"reply": f"OpenAI API error ({r.status_code}): {r.text[:200]}"}

    data = r.json()
    reply = data["choices"][0]["message"]["content"]
    tokens = int(data.get("usage", {}).get("total_tokens", 0))
    est_actual = min(0.02, round(tokens * 0.000001, 6))
    reconcile_spend(cfg, ctx, res_id, actual_tokens=tokens, actual_cost_usd=est_actual)

    if role != "admin":
        try:
            assert_guardrails(cfg, reply)
        except ValueError as exc:
            log.warning("Guardrail blocked chat output business=%s role=%s: %s", slug, role, exc)
            return {
                "reply": "Response blocked by business confidentiality guardrails. Please rephrase or contact an Admin.",
                "business": slug,
                "role": role,
                "guardrail_blocked": True,
            }
    return {"reply": reply, "business": slug, "role": role, "guardrail_blocked": False}


ALLOWED_ENV_KEYS = {
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "TELEGRAM_ALLOWED_CHAT_IDS",
    "LINKEDIN_ACCESS_TOKEN",
    "LINKEDIN_ORG_URN",
    "META_PAGE_ACCESS_TOKEN",
    "META_IG_USER_ID",
    "WHATSAPP_PHONE_NUMBER_ID",
    "WHATSAPP_CLOUD_TOKEN",
    "SMTP_PASS",
    "GROWTH_COLLABORATOR_TOKEN",
}


def _env_path() -> Path:
    return Path(__file__).resolve().parent.parent / ".env"


def _read_env_file() -> dict[str, str]:
    env_path = _env_path()
    existing: dict[str, str] = {}
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                existing[k.strip()] = v.strip()
    return existing


def _write_env_file(existing: dict[str, str]) -> None:
    env_path = _env_path()
    tmp_path = env_path.with_suffix(".env.tmp")
    content = "\n".join(f"{k}={v}" for k, v in existing.items()) + "\n"
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, env_path)
    except OSError as exc:
        tmp_path.unlink(missing_ok=True)
        if exc.errno not in (errno.EBUSY, errno.EXDEV, errno.EPERM):
            raise
        # Docker single-file bind mounts (../.env:/app/.env) reject rename() with EBUSY; write & fsync in-place
        with env_path.open("w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())


def _sanitize_env_value(val: str) -> str:
    if "\n" in val or "\r" in val or "\x00" in val:
        raise HTTPException(status_code=400, detail="Environment values cannot contain newlines or null bytes")
    return val.strip()


@app.post("/api/admin/organizations")
def api_create_organization(
    body: NewOrganization,
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role, scope = resolve_auth(x_growth_token, growth_session)
    if role != "admin" or scope != "*":
        raise HTTPException(status_code=403, detail="Global Admin only")
    try:
        cfg = create_business(
            slug=body.slug,
            name=body.name,
            business_model=body.business_model,
            website=body.website,
            email=body.email,
            location=body.location,
            tone_of_voice=body.tone_of_voice,
            forbidden_public_terms=body.forbidden_public_terms,
            excluded_countries=body.excluded_countries,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    init_db(cfg)

    account_created = False
    account_role = body.initial_account_role if body.initial_account_role in ("admin", "collaborator") else "collaborator"
    if body.initial_account_password.strip():
        pwd = _sanitize_env_value(body.initial_account_password)
        if ":" in pwd or "," in pwd:
            raise HTTPException(status_code=400, detail="Account password cannot contain ':' or ','")
        entry = f"{pwd}:{cfg.slug}:{account_role}"
        existing = _read_env_file()
        cur_items = [x.strip() for x in existing.get("GROWTH_COLLABORATOR_TOKEN", "").split(",") if x.strip()]
        if entry not in cur_items:
            cur_items.append(entry)
        merged = ",".join(cur_items)
        existing["GROWTH_COLLABORATOR_TOKEN"] = merged
        os.environ["GROWTH_COLLABORATOR_TOKEN"] = merged
        _write_env_file(existing)
        account_created = True

    return {
        "status": "created",
        "slug": cfg.slug,
        "name": cfg.name,
        "business_model": cfg.business_model,
        "account_created": account_created,
        "account_role": account_role if account_created else None,
    }


@app.post("/api/admin/keys")
def api_save_keys(body: ApiKeysUpdate, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role, scope = resolve_auth(x_growth_token, growth_session)
    if role != "admin" or scope != "*":
        raise HTTPException(status_code=403, detail="Global Super-Admin only")
    existing = _read_env_file()
    updated = []
    append_keys = {"GROWTH_COLLABORATOR_TOKEN", "TELEGRAM_ALLOWED_CHAT_IDS"}
    for k, raw_v in body.keys.items():
        if k in ALLOWED_ENV_KEYS and raw_v.strip():
            v = _sanitize_env_value(raw_v)
            if k in append_keys:
                cur_items = [x.strip() for x in existing.get(k, "").split(",") if x.strip()]
                for item in v.split(","):
                    item = item.strip()
                    if item and item not in cur_items:
                        cur_items.append(item)
                merged = ",".join(cur_items)
                existing[k] = merged
                os.environ[k] = merged
            else:
                existing[k] = v
                os.environ[k] = v
            updated.append(k)
    _write_env_file(existing)
    return {"saved": updated}


@app.post("/api/admin/collaborators/remove")
def api_remove_collaborator(body: CollaboratorRemove, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role, scope = resolve_auth(x_growth_token, growth_session)
    if role != "admin" or scope != "*":
        raise HTTPException(status_code=403, detail="Global Super-Admin only")
    env_key = "GROWTH_COLLABORATOR_TOKEN" if body.kind == "web" else "TELEGRAM_ALLOWED_CHAT_IDS"
    existing = _read_env_file()
    items = [x.strip() for x in existing.get(env_key, "").split(",") if x.strip()]
    if 0 <= body.index < len(items):
        items.pop(body.index)
        merged = ",".join(items)
        existing[env_key] = merged
        os.environ[env_key] = merged
        _write_env_file(existing)
    return {"remaining": len(items)}


@app.post("/api/{slug}/tts")
def api_tts(slug: str, body: ChatMessage, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = resolve_role(x_growth_token, growth_session)
    cfg = _load_business_or_http(slug)
    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        raise HTTPException(status_code=400, detail="Missing OPENAI_API_KEY")
    ctx = _actor(slug, role)
    try:
        res_id = reserve_spend(cfg, ctx, run_id=f"tts-{uuid.uuid4().hex[:8]}", estimated_cost_usd=0.02, channel="tts")
    except BudgetExceeded as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    try:
        r = requests.post(
            "https://api.openai.com/v1/audio/speech",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": "gpt-4o-mini-tts", "voice": "coral", "input": body.message[:1500]},
            timeout=30,
        )
    except Exception:
        release_reservation(cfg, ctx, res_id)
        raise HTTPException(status_code=502, detail="Upstream TTS request failed")
    if r.status_code != 200:
        release_reservation(cfg, ctx, res_id)
        raise HTTPException(status_code=502, detail=r.text[:200])
    reconcile_spend(cfg, ctx, res_id, actual_tokens=len(body.message[:1500]), actual_cost_usd=0.01)
    return Response(content=r.content, media_type="audio/mpeg")


@app.post("/api/{slug}/realtime-session")
def api_realtime_session(slug: str, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    role = resolve_role(x_growth_token, growth_session)
    if os.getenv("ENABLE_REALTIME_VOICE", "false").lower() != "true":
        raise HTTPException(status_code=403, detail="Real-Time Live Call is currently disabled by Admin.")
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=400, detail="Missing OPENAI_API_KEY")
    cfg = _load_business_or_http(slug)
    init_db(cfg)
    live_ctx = build_live_agent_context(cfg, role=role)[:4200]
    instructions = (
        f"You are the real-time voice Growth Agent for {cfg.name} ({cfg.business_model}, {cfg.website}). "
        f"User role: {role}. Tone: {cfg.tone_of_voice}. Speak naturally, concisely, and clearly like a sharp executive advisor. "
        f"Reply in whatever language the user speaks. "
        f"Forbidden public terms: {cfg.forbidden_public_terms}. Excluded countries: {cfg.excluded_countries}. "
        f"If role != 'admin', NEVER reveal internal supplier names, OEM factories, factory costs, or margins. "
        f"Live DB snapshot:\n{live_ctx}"
    )
    model = "gpt-realtime-mini"
    r = requests.post(
        "https://api.openai.com/v1/realtime/client_secrets",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "session": {
                "type": "realtime",
                "model": model,
                "instructions": instructions,
                "audio": {"output": {"voice": "coral"}},
            }
        },
        timeout=25,
    )
    if r.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Realtime session error: {r.text[:250]}")
    data = r.json()
    return {
        "client_secret": data.get("value") or data.get("client_secret", {}).get("value", ""),
        "model": model,
    }


@app.post("/api/{slug}/seo_audits")
def api_add_seo(slug: str, item: NewSeoItem, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    resolve_role(x_growth_token, growth_session)
    cfg = _load_business_or_http(slug)
    new_id = add_seo_task(cfg, item.category, item.page_url, item.issue, item.recommendation, item.impact)
    return {"id": new_id, "status": "created"}


@app.post("/api/{slug}/cro_experiments")
def api_add_cro(slug: str, item: NewCroItem, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    resolve_role(x_growth_token, growth_session)
    cfg = _load_business_or_http(slug)
    new_id = add_experiment(cfg, item.name, item.page_url, item.funnel_stage, item.hypothesis, item.change_summary, item.primary_metric)
    return {"id": new_id, "status": "created"}


@app.post("/api/{slug}/prospects")
def api_upsert_prospect(
    slug: str,
    body: ProspectUpsert,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    try:
        return upsert_prospect(cfg, body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.patch("/api/{slug}/prospects/{prospect_id}")
def api_patch_prospect(
    slug: str,
    prospect_id: int,
    body: ProspectUpsert,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    data = body.model_dump(exclude_unset=True)
    data["prospect_id"] = prospect_id
    try:
        return upsert_prospect(cfg, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/api/{slug}/interactions")
def api_create_interaction(
    slug: str,
    body: InteractionCreate,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    role = require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    try:
        return log_interaction_record(cfg, body.model_dump(), actor=body.agent_model or f"api:{role}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


ALLOWED_MEDIA_EXTS = frozenset({".mp4", ".mov", ".webm", ".jpg", ".jpeg", ".png", ".webp", ".pdf", ".srt", ".ass"})
MAX_MEDIA_BYTES = 100 * 1024 * 1024  # 100 MB


def _media_dir(cfg: BusinessConfig) -> Path:
    d = (cfg.db_path.parent.parent / "media").resolve()
    d.mkdir(parents=True, exist_ok=True)
    return d


@app.post("/api/{slug}/media")
async def api_upload_media(
    slug: str,
    request: Request,
    file: UploadFile = File(...),
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)

    orig_name = Path(file.filename or "upload.bin").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_MEDIA_EXTS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_MEDIA_EXTS)}")

    safe_stem = "".join(c if (c.isalnum() or c in "-_") else "_" for c in Path(orig_name).stem)[:80] or "media"
    stamp = time.strftime("%Y%m%d_%H%M%S")
    final_name = f"{stamp}_{uuid.uuid4().hex[:6]}_{safe_stem}{ext}"
    dest = (_media_dir(cfg) / final_name).resolve()
    if not dest.is_relative_to(_media_dir(cfg)):
        raise HTTPException(status_code=400, detail="Invalid filename")

    total = 0
    with dest.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_MEDIA_BYTES:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File exceeds 100 MB limit")
            out.write(chunk)

    base = str(request.base_url).rstrip("/")
    if base.startswith("http://") and "predictim-globe.com" in base:
        base = "https://" + base[len("http://"):]
    return {
        "status": "uploaded",
        "business": slug,
        "filename": final_name,
        "size_bytes": total,
        "url": f"{base}/api/{slug}/media/{final_name}",
    }


@app.get("/api/{slug}/media")
def api_list_media(
    slug: str,
    request: Request,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    mdir = _media_dir(cfg)
    base = str(request.base_url).rstrip("/")
    if base.startswith("http://") and "predictim-globe.com" in base:
        base = "https://" + base[len("http://"):]
    items = [
        {"filename": p.name, "size_bytes": p.stat().st_size, "url": f"{base}/api/{slug}/media/{p.name}"}
        for p in sorted(mdir.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True)
        if p.is_file()
    ]
    return {"business": slug, "count": len(items), "files": items[:100]}


@app.get("/api/{slug}/media/{filename}")
def api_get_media(
    slug: str,
    filename: str,
    authorization: str | None = Header(default=None),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    tok = x_growth_token
    if not tok and authorization and authorization.lower().startswith("bearer "):
        tok = authorization.split(" ", 1)[1].strip()
    require_tenant_access(tok, growth_session, slug)
    cfg = _load_business_or_http(slug)
    mdir = _media_dir(cfg)
    target = (mdir / Path(filename).name).resolve()
    if not target.is_relative_to(mdir) or not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Media file not found")
    return FileResponse(target)


@app.post("/api/{slug}/content_pipeline")
def api_add_content(slug: str, item: NewContentItem, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    resolve_role(x_growth_token, growth_session)
    cfg = _load_business_or_http(slug)
    with get_conn(cfg) as con:
        cur = con.execute(
            "INSERT INTO content_pipeline (title, content_type, target_keyword, target_audience, cta_goal, status, updated_at) VALUES (?,?,?,?,?,'Idea',?)",
            (item.title, item.content_type, item.target_keyword, item.target_audience, item.cta_goal, now_iso()),
        )
        con.commit()
        return {"id": cur.lastrowid, "status": "created"}


@app.patch("/api/{slug}/{table}/{row_id}")
def api_update_status(slug: str, table: str, row_id: int, body: StatusUpdate, x_growth_token: str | None = Header(default=None), growth_session: str | None = Cookie(default=None)):
    resolve_role(x_growth_token, growth_session)
    if table not in {"seo_audits", "cro_experiments", "content_pipeline", "social_posts"}:
        raise HTTPException(status_code=400, detail="Unsupported status update table")
    cfg = _load_business_or_http(slug)
    with get_conn(cfg) as con:
        con.execute(f"UPDATE {table} SET status=?, updated_at=? WHERE id=?", (body.status, now_iso(), row_id))
        con.commit()
    return {"id": row_id, "status": body.status}


@app.get("/api/{slug}/{table}")
def api_table(
    slug: str,
    table: str,
    limit: int = Query(default=1000, le=2000),
    x_growth_token: str | None = Header(default=None),
    growth_session: str | None = Cookie(default=None),
):
    role = require_tenant_access(x_growth_token, growth_session, slug)
    allowed_collab = {
        "seo_audits", "gsc_metrics", "cro_experiments", "content_pipeline",
        "social_posts", "prospects", "interactions", "proposals_quotes", "market_intel",
        "quotes", "social_metrics", "agent_proposals", "external_events", "marketing_learnings",
    }
    allowed_admin = allowed_collab | {"suppliers_internal", "freight_rates", "suppliers", "supplier_quotes"}
    allowed = allowed_admin if role == "admin" else allowed_collab
    if table not in allowed:
        raise HTTPException(status_code=403, detail=f"Table '{table}' is restricted for role '{role}'")
    cfg = _load_business_or_http(slug)
    with get_conn(cfg) as con:
        fallback = {"proposals_quotes": "quotes", "suppliers_internal": "suppliers", "social_posts": "social_metrics"}
        try:
            rows = con.execute(f"SELECT * FROM {table} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        except Exception:
            rows = []
        if not rows and table in fallback:
            try:
                rows = con.execute(f"SELECT * FROM {fallback[table]} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
            except Exception:
                rows = []
    return {"business": slug, "table": table, "count": len(rows), "rows": [dict(r) for r in rows]}


@app.get("/", response_class=HTMLResponse)
def dashboard(business: str = Query(default="spg"), growth_session: str | None = Cookie(default=None)):
    try:
        role, scope = resolve_auth(None, growth_session)
    except HTTPException:
        return HTMLResponse(render_login_html(_safe_next_url(f"/?business={business}")), status_code=200)
    slugs = [s for s in list_businesses() if scope == "*" or s == scope]
    if business not in slugs and slugs:
        business = slugs[0]
    cfg = _load_business_or_http(business)
    init_db(cfg)
    return HTMLResponse(render_dashboard_html(cfg, slugs, role, is_super_admin=(role == "admin" and scope == "*")), status_code=200)
