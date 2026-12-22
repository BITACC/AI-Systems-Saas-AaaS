"""
24/7 Observe-Only Business, Social, Email & Uptime Observer for SPG Multi-Business AI Growth OS.

HARD SAFETY RULE:
- Strictly OBSERVE, ANALYZE, LOG, and ALERT (Telegram) ONLY.
- NEVER sends emails, NEVER auto-replies to any customer/prospect/supplier,
  NEVER marks inbox messages as read, and NEVER publishes posts without explicit human approval.
"""
from __future__ import annotations

import datetime
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr, parsedate_to_datetime
import hashlib
import imaplib
import json
import logging
import os
import re
import ssl
from typing import Any
import urllib.request

from .aaas_runtime import get_usage_summary
from .config import BusinessConfig, list_businesses, load_business
from .connectors import get_org_connector_secret
from .db import get_conn, init_db, now_iso
from .seo_engine import find_gsc_quick_wins

log = logging.getLogger("growth.observer")

IMAP_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
AUTO_SENDERS = frozenset({"mailer-daemon", "postmaster", "noreply", "no-reply", "donotreply", "do-not-reply"})


def send_telegram_alert(text: str, cfg: BusinessConfig | None = None) -> dict[str, Any]:
    """Push an observe-only notification to the organization's Telegram chat (or global Admin fallback)."""
    org_tg = get_org_connector_secret(cfg, "telegram") if cfg else {}
    token = (org_tg.get("bot_token") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (org_tg.get("chat_id") or os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat_id:
        return {"status": "skipped", "reason": "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not configured"}
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    chunks = [text[i : i + 3800] for i in range(0, len(text), 3800)] or [""]
    sent = 0
    for chunk in chunks:
        payload = json.dumps({"chat_id": chat_id, "text": chunk}).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                if 200 <= resp.status < 300:
                    sent += 1
        except Exception as exc:
            log.warning("Telegram alert failed: %s", exc)
            return {"status": "error", "error": str(exc), "sent": sent}
    return {"status": "ok", "sent": sent}


def _http_probe(url: str, timeout: int = 10) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "SPG-Growth-Observer/3.0"}, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"url": url, "ok": 200 <= resp.status < 400, "status_code": resp.status}
    except Exception as exc:
        return {"url": url, "ok": False, "error": str(exc)}


def check_service_health(slugs: list[str] | None = None) -> dict[str, Any]:
    """Observe-only uptime check for Growth API, business websites, and daily spend caps."""
    target_slugs = slugs or list_businesses()
    api_url = (os.getenv("GROWTH_HEALTH_URL") or "https://growth.predictim-globe.com/health").strip()
    checks: dict[str, dict[str, Any]] = {"growth_api": _http_probe(api_url)}
    spend_alerts: list[str] = []

    for slug in target_slugs:
        cfg = load_business(slug)
        if cfg.website:
            checks[f"website:{slug}"] = _http_probe(cfg.website)
        try:
            usage = get_usage_summary(cfg)
            cap = float(usage.get("daily_cap_usd") or 0.0)
            spent = float(usage.get("spent_usd") or 0.0)
            if cap > 0 and (spent / cap) >= 0.8:
                spend_alerts.append(f"{cfg.name}: ${spent:.2f} / ${cap:.2f} ({(spent / cap) * 100:.0f}% of daily cap)")
        except Exception as exc:
            log.warning("Spend usage check failed for %s: %s", slug, exc)

    down = [name for name, res in checks.items() if not res.get("ok")]
    return {
        "checked_at": now_iso(),
        "all_ok": len(down) == 0 and len(spend_alerts) == 0,
        "down": down,
        "checks": checks,
        "spend_alerts": spend_alerts,
    }


def _parse_inbound_email(raw: bytes, uid: str, validity: str, received: str, mailbox_addr: str) -> dict[str, str] | None:
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    sender = parseaddr(str(msg.get("From", "")))[1].casefold()
    subject = " ".join(str(msg.get("Subject", "")).split())[:300]
    if (
        not sender
        or sender == mailbox_addr.casefold()
        or not subject
        or str(msg.get("Auto-Submitted", "no")).lower().strip() != "no"
        or str(msg.get("Precedence", "")).lower().strip() in {"bulk", "junk", "list"}
        or msg.get("List-Id")
        or msg.get_content_type() == "multipart/report"
        or sender.split("@")[0] in AUTO_SENDERS
    ):
        return None

    preview_lines: list[str] = []
    part = msg.get_body(preferencelist=("plain",))
    if part is not None:
        for line in part.get_content(errors="replace").splitlines():
            if line.lstrip().startswith(">") or re.match(
                r"^\s*(On .+ wrote:|From:|De:|Le .+ a écrit\s*:|--\s*$|-+\s*Original Message)", line, re.I
            ):
                break
            if line.strip():
                preview_lines.append(line.strip())
    preview = " ".join(" ".join(preview_lines).split())[:220]
    msgid = str(msg.get("Message-ID", "")).strip()
    identity = f"{sender}:{msgid}" if re.fullmatch(r"<[^<>\s]+>", msgid) else f"{validity}:{uid}"
    fp = hashlib.sha256(f"{mailbox_addr.casefold()}:{identity}".encode("utf-8")).hexdigest()
    return {
        "fingerprint": fp,
        "sender": sender,
        "subject": subject,
        "preview": preview,
        "received": received,
    }


def _resolve_imap_credentials(cfg: BusinessConfig) -> tuple[str, str, str]:
    org_imap = get_org_connector_secret(cfg, "imap_email")
    if org_imap.get("user") and org_imap.get("password"):
        return (org_imap.get("host") or "imap.hostinger.com").strip(), org_imap["user"].strip(), org_imap["password"].strip()
    slug_key = cfg.slug.upper().replace("-", "_")
    host = (os.getenv(f"IMAP_HOST_{slug_key}") or os.getenv("IMAP_HOST") or "imap.hostinger.com").strip()
    user = (os.getenv(f"IMAP_USER_{slug_key}") or "").strip()
    password = (os.getenv(f"IMAP_PASS_{slug_key}") or "").strip()
    if not user and cfg.email:
        smtp_user = (os.getenv("SMTP_USER") or "").strip()
        smtp_pass = (os.getenv("SMTP_PASS") or "").strip()
        if smtp_pass and (not smtp_user or smtp_user.casefold() == cfg.email.casefold()):
            user = cfg.email
            password = smtp_pass
    return host, user, password


def observe_imap_inbox(cfg: BusinessConfig, days: int = 2, limit: int = 200) -> dict[str, Any]:
    """
    Strictly READ-ONLY IMAP observation:
    - Opens INBOX with readonly=True and uses BODY.PEEK so flags/read-status are NEVER mutated.
    - NEVER sends any email or auto-reply.
    - Deduplicates newly observed human emails in external_events (source='imap-observer').
    """
    host, user, password = _resolve_imap_credentials(cfg)
    if not user or not password:
        return {"status": "not_configured", "business": cfg.slug, "new_messages": []}

    init_db(cfg)
    since_dt = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    since_str = f"{since_dt.day:02}-{IMAP_MONTHS[since_dt.month - 1]}-{since_dt.year}"
    observed: list[dict[str, str]] = []
    skipped = 0

    with imaplib.IMAP4_SSL(host, 993, ssl_context=ssl.create_default_context(), timeout=20) as box:
        box.login(user, password)
        if box.select("INBOX", readonly=True)[0] != "OK":
            raise RuntimeError(f"Cannot open INBOX read-only for {user}")
        validity_raw = box.response("UIDVALIDITY")[1][0]
        validity = validity_raw.decode() if isinstance(validity_raw, bytes) else str(validity_raw or "0")
        status, hits = box.uid("SEARCH", None, "SINCE", since_str)
        if status != "OK":
            raise RuntimeError("IMAP UID SEARCH failed")
        uids = (hits[0] or b"").split()[-limit:]
        for uid in uids:
            uid_s = uid.decode()
            st, recs = box.uid(
                "FETCH",
                uid,
                "(INTERNALDATE BODY.PEEK[]<0.32768>)",
            )
            if st != "OK":
                continue
            item = next((r for r in recs if isinstance(r, tuple)), None)
            if item is None:
                continue
            stamp = re.search(rb'INTERNALDATE "([^"]+)"', item[0])
            if stamp:
                try:
                    dt = parsedate_to_datetime(stamp[1].decode().replace("-", " ", 2))
                    received = dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                except Exception:
                    received = now_iso()
            else:
                received = now_iso()
            parsed = _parse_inbound_email(item[1], uid_s, validity, received, user)
            if parsed:
                observed.append(parsed)
            else:
                skipped += 1

    new_messages: list[dict[str, str]] = []
    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        for m in observed:
            idem = f"imap:{m['fingerprint']}"
            exists = con.execute(
                "SELECT id FROM external_events WHERE tenant_id = ? AND source = 'imap-observer' AND idempotency_key = ?",
                (cfg.slug, idem),
            ).fetchone()
            if exists:
                continue
            payload_json = json.dumps(
                {"sender": m["sender"], "subject": m["subject"], "received": m["received"], "observe_only": True},
                sort_keys=True,
            )
            p_hash = hashlib.sha256(payload_json.encode("utf-8")).hexdigest()
            con.execute(
                "INSERT INTO external_events "
                "(tenant_id, source, event_type, idempotency_key, title, summary, payload_json, payload_hash, linked_table, linked_row_id, reported_by, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    cfg.slug,
                    "imap-observer",
                    "inbound_email_observed",
                    idem,
                    f"Inbound email from {m['sender']}",
                    f"{m['subject']} — {m['preview']}"[:400],
                    payload_json,
                    p_hash,
                    "",
                    None,
                    "scheduler:observe-only",
                    ts,
                ),
            )
            new_messages.append(m)

    return {
        "status": "ok",
        "business": cfg.slug,
        "mailbox": user,
        "checked": len(observed) + skipped,
        "new_messages": new_messages,
    }


def sync_social_analytics(cfg: BusinessConfig) -> dict[str, Any]:
    """
    Phase 2 read-only social metrics pullers (auto-activate when API keys are set in .env):
    - YouTube Data API v3: YOUTUBE_API_KEY + YOUTUBE_CHANNEL_ID_<SLUG> (or YOUTUBE_CHANNEL_ID)
    - Meta Graph API: META_PAGE_ACCESS_TOKEN + META_IG_USER_ID (planned connector)
    - LinkedIn API: LINKEDIN_ACCESS_TOKEN + LINKEDIN_ORG_URN (planned connector)
    """
    results: dict[str, Any] = {}
    slug_key = cfg.slug.upper().replace("-", "_")

    org_yt = get_org_connector_secret(cfg, "youtube")
    yt_key = (org_yt.get("api_key") or os.getenv("YOUTUBE_API_KEY") or "").strip()
    yt_channel = (org_yt.get("channel_id") or os.getenv(f"YOUTUBE_CHANNEL_ID_{slug_key}") or os.getenv("YOUTUBE_CHANNEL_ID") or "").strip()
    if yt_key and yt_channel:
        try:
            url = (
                "https://www.googleapis.com/youtube/v3/channels"
                f"?part=statistics,snippet&id={yt_channel}&key={yt_key}"
            )
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            items = data.get("items") or []
            if items:
                stats = items[0].get("statistics", {})
                views = int(stats.get("viewCount", 0))
                subs = int(stats.get("subscriberCount", 0))
                videos = int(stats.get("videoCount", 0))
                today_str = datetime.date.today().isoformat()
                post_ref = f"YouTube Channel Totals ({yt_channel}: {subs} subs, {videos} videos)"
                try:
                    init_db(cfg)
                    with get_conn(cfg, immediate=True) as con:
                        existing = con.execute(
                            "SELECT id FROM social_metrics WHERE platform = 'youtube' AND recorded_at = ? AND post_ref LIKE ?",
                            (today_str, f"YouTube Channel Totals ({yt_channel}%"),
                        ).fetchone()
                        if existing:
                            con.execute(
                                "UPDATE social_metrics SET post_ref = ?, views = ? WHERE id = ?",
                                (post_ref, views, existing["id"]),
                            )
                        else:
                            con.execute(
                                "INSERT INTO social_metrics (platform, post_ref, views, engagements, whatsapp_clicks, recorded_at) "
                                "VALUES ('youtube', ?, ?, 0, 0, ?)",
                                (post_ref, views, today_str),
                            )
                except Exception as db_exc:
                    log.warning("Could not persist YouTube metrics for %s: %s", cfg.slug, db_exc)
                results["youtube"] = {"status": "ok", "views": views, "subscribers": subs, "videos": videos}
            else:
                results["youtube"] = {"status": "empty", "channel_id": yt_channel}
        except Exception as exc:
            results["youtube"] = {"status": "error", "error": str(exc)}
    else:
        results["youtube"] = {"status": "not_configured"}

    org_fb = get_org_connector_secret(cfg, "facebook")
    org_ig = get_org_connector_secret(cfg, "instagram")
    org_li = get_org_connector_secret(cfg, "linkedin")
    results["meta"] = (
        {"status": "configured_pending_sync"}
        if (org_fb.get("page_access_token") or org_ig.get("access_token") or (os.getenv("META_PAGE_ACCESS_TOKEN") or "").strip())
        else {"status": "not_configured"}
    )
    results["linkedin"] = (
        {"status": "configured_pending_sync"}
        if (org_li.get("access_token") or (os.getenv("LINKEDIN_ACCESS_TOKEN") or "").strip())
        else {"status": "not_configured"}
    )
    return {"business": cfg.slug, "checked_at": now_iso(), "platforms": results}


def analyze_business_state(cfg: BusinessConfig) -> dict[str, Any]:
    """Read-only analytical snapshot of Social, CRM/BD, SEO, GSC, and Approval Inbox for one business."""
    init_db(cfg)
    today_str = datetime.date.today().isoformat()
    overdue_social: list[dict[str, Any]] = []
    overdue_followups: list[dict[str, Any]] = []
    active_deals_count = 0
    open_high_seo = 0
    pending_approvals = 0
    stale_social_metrics = False
    last_social_metric_date = ""

    with get_conn(cfg) as con:
        for r in con.execute(
            "SELECT id, platform, format, scheduled_at, status, title FROM social_posts "
            "WHERE status IN ('Ready', 'Planned', 'Scheduled') AND scheduled_at != '' ORDER BY scheduled_at ASC"
        ).fetchall():
            sched_day = str(r["scheduled_at"])[:10]
            if sched_day <= today_str:
                overdue_social.append(dict(r))

        try:
            row = con.execute("SELECT MAX(recorded_at) AS d FROM social_metrics").fetchone()
            last_social_metric_date = str((row["d"] if row else "") or "")
            if last_social_metric_date:
                last_dt = datetime.date.fromisoformat(last_social_metric_date[:10])
                stale_social_metrics = (datetime.date.today() - last_dt).days > 7
        except Exception:
            last_social_metric_date = ""

        try:
            active_deals_count = int(
                con.execute(
                    "SELECT COUNT(*) AS c FROM prospects WHERE stage IN ('Replied', 'Responded', 'Quoted', 'RFQ', 'Proposal', 'Discovery')"
                ).fetchone()["c"]
            )
            for r in con.execute(
                "SELECT id, company, country, stage, next_followup FROM prospects "
                "WHERE next_followup != '' AND next_followup <= ? AND stage NOT IN ('Won', 'Lost', 'Bounced') "
                "ORDER BY next_followup ASC LIMIT 10",
                (today_str,),
            ).fetchall():
                overdue_followups.append(dict(r))
        except Exception:
            pass

        open_high_seo = int(
            con.execute(
                "SELECT COUNT(*) AS c FROM seo_audits WHERE status IN ('Open', 'In Progress') AND impact IN ('Critical', 'High')"
            ).fetchone()["c"]
        )
        pending_approvals = int(
            con.execute(
                "SELECT COUNT(*) AS c FROM agent_proposals WHERE tenant_id = ? AND status = 'proposed'",
                (cfg.slug,),
            ).fetchone()["c"]
        )

    gsc_wins = find_gsc_quick_wins(cfg)[:3]
    return {
        "business": cfg.slug,
        "name": cfg.name,
        "date": today_str,
        "overdue_social_count": len(overdue_social),
        "overdue_social": overdue_social[:5],
        "last_social_metric_date": last_social_metric_date,
        "stale_social_metrics": stale_social_metrics,
        "active_deals_count": active_deals_count,
        "overdue_followups_count": len(overdue_followups),
        "overdue_followups": overdue_followups[:5],
        "open_high_seo": open_high_seo,
        "pending_approvals": pending_approvals,
        "top_gsc_quick_wins": gsc_wins,
    }


def build_daily_briefing(slugs: list[str] | None = None, include_health: bool = True) -> str:
    """Builds a concise observe-only Morning Briefing ready for Telegram or CLI output."""
    target_slugs = slugs or list_businesses()
    lines = [f"Daily Growth Briefing ({datetime.date.today().isoformat()}) — Observe-Only"]
    if include_health:
        health = check_service_health(target_slugs)
        if health["all_ok"]:
            lines.append("Services: ALL OK")
        else:
            if health["down"]:
                lines.append(f"Services DOWN: {', '.join(health['down'])}")
            if health["spend_alerts"]:
                lines.append("Spend cap alerts: " + "; ".join(health["spend_alerts"]))

    for slug in target_slugs:
        cfg = load_business(slug)
        st = analyze_business_state(cfg)
        lines.append("")
        lines.append(f"[{st['name']}]")
        lines.append(
            f"- BD/CRM: {st['active_deals_count']} active deals | {st['overdue_followups_count']} overdue follow-ups | {st['pending_approvals']} pending approvals"
        )
        social_note = f"{st['overdue_social_count']} overdue posts"
        if st["stale_social_metrics"]:
            social_note += f" (social_metrics stale since {st['last_social_metric_date']})"
        lines.append(f"- Social: {social_note}")
        lines.append(f"- SEO/GSC: {st['open_high_seo']} open High/Critical SEO tasks | {len(st['top_gsc_quick_wins'])} top GSC quick wins")
        if st["overdue_social"]:
            titles = "; ".join(f"{p['platform']}: {p['title'][:45]}" for p in st["overdue_social"][:3])
            lines.append(f"  Overdue social: {titles}")
        if st["overdue_followups"]:
            leads = "; ".join(f"{p['company']} ({p['country']}, due {p['next_followup']})" for p in st["overdue_followups"][:3])
            lines.append(f"  Overdue follow-ups: {leads}")

    lines.append("")
    lines.append("Mode: Observe-Only (no emails or posts were sent automatically).")
    return "\n".join(lines)
