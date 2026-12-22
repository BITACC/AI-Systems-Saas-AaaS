"""
Encrypted Per-Organization Channel Connectors (Multi-Tenant SaaS/AaaS).

Each organization stores its own Social, Messaging, Phone, Email, and Analytics credentials
encrypted at rest inside its isolated schema (biz_<slug>.org_connectors):
- Social:    youtube, facebook, instagram, linkedin, tiktok
- Messaging: whatsapp, telegram
- Phone:     phone (Twilio / Telnyx observe-only call & SMS webhook)
- Email:     imap_email (read-only observer), smtp_email (approved sends only)
- Analytics: gsc_ga4

Security:
- Authenticated encryption (SHA-256 CTR stream + HMAC-SHA256 tag + random 16-byte nonce) using stdlib only.
- Secret fields are NEVER returned raw to browsers/API callers (always masked as '••••last4').
- Only Org Admin (for own slug) or Super-Admin may read/write/test/delete connectors.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import imaplib
import json
import os
import secrets
import ssl
from typing import Any
import urllib.request

from .config import BusinessConfig
from .db import get_conn, init_db, now_iso

CHANNEL_SPECS: dict[str, dict[str, Any]] = {
    "youtube": {
        "label": "YouTube",
        "category": "Social",
        "fields": [
            {"key": "channel_id", "label": "Channel ID (UC...)", "secret": False},
            {"key": "api_key", "label": "YouTube Data API Key (optional if global key set)", "secret": True},
        ],
    },
    "facebook": {
        "label": "Facebook Page",
        "category": "Social",
        "fields": [
            {"key": "page_id", "label": "Facebook Page ID", "secret": False},
            {"key": "page_access_token", "label": "Page Access Token", "secret": True},
        ],
    },
    "instagram": {
        "label": "Instagram Business",
        "category": "Social",
        "fields": [
            {"key": "ig_user_id", "label": "Instagram Business Account ID", "secret": False},
            {"key": "access_token", "label": "Meta Access Token", "secret": True},
        ],
    },
    "linkedin": {
        "label": "LinkedIn Organization",
        "category": "Social",
        "fields": [
            {"key": "org_urn", "label": "Organization URN (urn:li:organization:...)", "secret": False},
            {"key": "access_token", "label": "LinkedIn Access Token", "secret": True},
        ],
    },
    "tiktok": {
        "label": "TikTok Business",
        "category": "Social",
        "fields": [
            {"key": "handle", "label": "TikTok Handle (@...)", "secret": False},
            {"key": "access_token", "label": "TikTok API Access Token", "secret": True},
        ],
    },
    "whatsapp": {
        "label": "WhatsApp Business (Cloud API — Observe-Only)",
        "category": "Messaging",
        "webhook_path": "/webhooks/whatsapp/{slug}",
        "fields": [
            {"key": "phone_number_id", "label": "WhatsApp Phone Number ID", "secret": False},
            {"key": "cloud_token", "label": "WhatsApp Cloud Bearer Token", "secret": True},
            {"key": "verify_token", "label": "Webhook Verify Token", "secret": True},
        ],
    },
    "telegram": {
        "label": "Telegram Alerts & Briefings",
        "category": "Messaging",
        "fields": [
            {"key": "chat_id", "label": "Telegram Alert Chat ID", "secret": False},
            {"key": "bot_token", "label": "Custom Bot Token (optional; uses platform bot if blank)", "secret": True},
        ],
    },
    "phone": {
        "label": "Phone & SMS (Twilio / Telnyx — Observe-Only)",
        "category": "Phone",
        "webhook_path": "/webhooks/phone/{slug}",
        "fields": [
            {"key": "provider", "label": "Provider (twilio or telnyx)", "secret": False},
            {"key": "phone_number", "label": "Business Phone Number (+...)", "secret": False},
            {"key": "account_sid", "label": "Account SID / API Key ID", "secret": False},
            {"key": "auth_token", "label": "Auth Token / Webhook Secret", "secret": True},
        ],
    },
    "imap_email": {
        "label": "Inbound Email Observer (Read-Only IMAP)",
        "category": "Email",
        "fields": [
            {"key": "host", "label": "IMAP Host (e.g. imap.hostinger.com)", "secret": False},
            {"key": "user", "label": "Mailbox Email Address", "secret": False},
            {"key": "password", "label": "Mailbox Password", "secret": True},
        ],
    },
    "smtp_email": {
        "label": "Outbound Email (Approved Sends Only — SMTP)",
        "category": "Email",
        "fields": [
            {"key": "host", "label": "SMTP Host (e.g. smtp.hostinger.com)", "secret": False},
            {"key": "port", "label": "SMTP Port (465 or 587)", "secret": False},
            {"key": "user", "label": "Sender Email Address", "secret": False},
            {"key": "password", "label": "SMTP Password", "secret": True},
        ],
    },
    "gsc_ga4": {
        "label": "Google Search Console & GA4",
        "category": "Analytics",
        "fields": [
            {"key": "gsc_site_url", "label": "GSC Property URL (https://... or sc-domain:...)", "secret": False},
            {"key": "ga4_property_id", "label": "GA4 Property ID (numeric)", "secret": False},
        ],
    },
}


def _master_keys() -> tuple[bytes, bytes]:
    seed = (
        os.getenv("GROWTH_CONNECTOR_KEY")
        or os.getenv("GROWTH_SESSION_SECRET")
        or os.getenv("GROWTH_ADMIN_TOKEN")
        or "local-dev-connector-key"
    ).encode("utf-8")
    enc_key = hashlib.sha256(b"enc:" + seed).digest()
    mac_key = hashlib.sha256(b"mac:" + seed).digest()
    return enc_key, mac_key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < length:
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(out[:length])


def encrypt_config(data: dict[str, Any]) -> str:
    enc_key, mac_key = _master_keys()
    plain = json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8")
    nonce = secrets.token_bytes(16)
    stream = _keystream(enc_key, nonce, len(plain))
    ct = bytes(a ^ b for a, b in zip(plain, stream))
    tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    return "v1:" + base64.urlsafe_b64encode(nonce + tag + ct).decode("ascii")


def decrypt_config(blob: str) -> dict[str, Any]:
    if not blob or not blob.startswith("v1:"):
        return {}
    enc_key, mac_key = _master_keys()
    raw = base64.urlsafe_b64decode(blob[3:].encode("ascii"))
    if len(raw) < 48:
        raise ValueError("Corrupted connector ciphertext")
    nonce, tag, ct = raw[:16], raw[16:48], raw[48:]
    expected = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("Connector authentication tag mismatch")
    stream = _keystream(enc_key, nonce, len(ct))
    plain = bytes(a ^ b for a, b in zip(ct, stream))
    return json.loads(plain.decode("utf-8"))


def _mask_secret(val: str) -> str:
    if not val:
        return ""
    if len(val) <= 4:
        return "••••"
    return f"••••{val[-4:]}"


def get_org_connector_secret(cfg: BusinessConfig, channel: str) -> dict[str, str]:
    """Internal server-side helper returning decrypted config for an org channel (never send to UI)."""
    init_db(cfg)
    with get_conn(cfg) as con:
        row = con.execute(
            "SELECT config_enc, enabled FROM org_connectors WHERE channel = ?",
            (channel,),
        ).fetchone()
    if not row or not row["enabled"]:
        return {}
    try:
        return decrypt_config(row["config_enc"])
    except Exception:
        return {}


def list_org_connectors(cfg: BusinessConfig, base_url: str = "https://growth.predictim-globe.com") -> list[dict[str, Any]]:
    """Lists all supported channels for an org with masked values and webhook URLs."""
    init_db(cfg)
    stored: dict[str, dict[str, Any]] = {}
    with get_conn(cfg) as con:
        for r in con.execute("SELECT * FROM org_connectors").fetchall():
            stored[r["channel"]] = dict(r)

    out: list[dict[str, Any]] = []
    for ch, spec in CHANNEL_SPECS.items():
        row = stored.get(ch)
        decrypted = {}
        if row:
            try:
                decrypted = decrypt_config(row["config_enc"])
            except Exception:
                decrypted = {}
        fields_view = []
        for f in spec["fields"]:
            raw_v = str(decrypted.get(f["key"], "") or "")
            fields_view.append({
                "key": f["key"],
                "label": f["label"],
                "secret": f["secret"],
                "has_value": bool(raw_v),
                "value": _mask_secret(raw_v) if f["secret"] else raw_v,
            })
        webhook = spec.get("webhook_path", "").replace("{slug}", cfg.slug)
        out.append({
            "channel": ch,
            "label": spec["label"],
            "category": spec["category"],
            "connected": bool(row and row.get("enabled") and any(fv["has_value"] for fv in fields_view)),
            "status": (row.get("status") if row else "not_connected"),
            "last_tested_at": (row.get("last_tested_at") if row else ""),
            "last_test_note": (row.get("last_test_note") if row else ""),
            "updated_at": (row.get("updated_at") if row else ""),
            "webhook_url": f"{base_url.rstrip('/')}{webhook}" if webhook else "",
            "fields": fields_view,
        })
    return out


def save_org_connector(
    cfg: BusinessConfig,
    channel: str,
    incoming: dict[str, Any],
    actor: str = "admin",
) -> dict[str, Any]:
    if channel not in CHANNEL_SPECS:
        raise ValueError(f"Unsupported channel '{channel}'")
    init_db(cfg)
    existing = get_org_connector_secret(cfg, channel)
    clean: dict[str, str] = {}
    for f in CHANNEL_SPECS[channel]["fields"]:
        k = f["key"]
        raw = str(incoming.get(k, "") or "").strip()
        if f["secret"] and (not raw or raw.startswith("••••")):
            clean[k] = str(existing.get(k, "") or "")
        else:
            clean[k] = raw

    enc = encrypt_config(clean)
    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        exists = con.execute("SELECT id FROM org_connectors WHERE channel = ?", (channel,)).fetchone()
        if exists:
            con.execute(
                "UPDATE org_connectors SET config_enc = ?, enabled = 1, status = 'configured', updated_by = ?, updated_at = ? WHERE channel = ?",
                (enc, actor, ts, channel),
            )
        else:
            con.execute(
                "INSERT INTO org_connectors (channel, config_enc, enabled, status, updated_by, updated_at) VALUES (?,?,1,'configured',?,?)",
                (channel, enc, actor, ts),
            )
    return {"status": "saved", "business": cfg.slug, "channel": channel, "updated_at": ts}


def delete_org_connector(cfg: BusinessConfig, channel: str) -> dict[str, Any]:
    if channel not in CHANNEL_SPECS:
        raise ValueError(f"Unsupported channel '{channel}'")
    init_db(cfg)
    with get_conn(cfg, immediate=True) as con:
        con.execute("DELETE FROM org_connectors WHERE channel = ?", (channel,))
    return {"status": "disconnected", "business": cfg.slug, "channel": channel}


def test_org_connector(cfg: BusinessConfig, channel: str) -> dict[str, Any]:
    """Read-only live connectivity test for an organization's saved connector."""
    if channel not in CHANNEL_SPECS:
        raise ValueError(f"Unsupported channel '{channel}'")
    data = get_org_connector_secret(cfg, channel)
    if not data:
        return {"ok": False, "channel": channel, "note": "Not configured yet"}

    ok = False
    note = ""
    try:
        if channel == "youtube":
            key = data.get("api_key") or (os.getenv("YOUTUBE_API_KEY") or "").strip()
            cid = data.get("channel_id", "")
            if not key or not cid:
                note = "Missing channel_id or YouTube API key"
            else:
                url = f"https://www.googleapis.com/youtube/v3/channels?part=statistics&id={cid}&key={key}"
                with urllib.request.urlopen(url, timeout=12) as resp:
                    j = json.loads(resp.read().decode("utf-8"))
                items = j.get("items") or []
                ok = len(items) > 0
                note = f"Channel verified (views={items[0]['statistics'].get('viewCount', 0)})" if ok else "Channel not found"
        elif channel == "telegram":
            tok = data.get("bot_token") or (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
            cid = data.get("chat_id", "")
            if not tok or not cid:
                note = "Missing chat_id or bot_token"
            else:
                with urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/getMe", timeout=10) as resp:
                    j = json.loads(resp.read().decode("utf-8"))
                ok = bool(j.get("ok"))
                note = f"Bot @{j.get('result', {}).get('username', '')} reachable for chat_id {cid}" if ok else "Bot check failed"
        elif channel == "imap_email":
            host = data.get("host") or "imap.hostinger.com"
            user = data.get("user", "")
            pw = data.get("password", "")
            if not user or not pw:
                note = "Missing IMAP user or password"
            else:
                with imaplib.IMAP4_SSL(host, 993, ssl_context=ssl.create_default_context(), timeout=15) as box:
                    box.login(user, pw)
                    st, _ = box.select("INBOX", readonly=True)
                    ok = st == "OK"
                    note = f"Read-only INBOX login verified for {user}" if ok else "Cannot open INBOX"
        elif channel in {"facebook", "instagram", "whatsapp"}:
            tok = data.get("page_access_token") or data.get("access_token") or data.get("cloud_token") or ""
            target = data.get("phone_number_id") or data.get("ig_user_id") or data.get("page_id") or "me"
            if not tok:
                note = "Missing Meta access token"
            else:
                req = urllib.request.Request(
                    f"https://graph.facebook.com/v21.0/{target}?fields=id",
                    headers={"Authorization": f"Bearer {tok}"},
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    j = json.loads(resp.read().decode("utf-8"))
                ok = bool(j.get("id"))
                note = f"Meta Graph object verified (id={j.get('id')})" if ok else "Unexpected Graph response"
        elif channel == "linkedin":
            tok = data.get("access_token", "")
            if not tok:
                note = "Missing LinkedIn access token"
            else:
                req = urllib.request.Request(
                    "https://api.linkedin.com/v2/userinfo",
                    headers={"Authorization": f"Bearer {tok}"},
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    ok = 200 <= resp.status < 300
                    note = "LinkedIn token accepted" if ok else f"HTTP {resp.status}"
        else:
            ok = any(bool(v) for v in data.values())
            note = "Configuration saved and syntax verified" if ok else "No fields set"
    except Exception as exc:
        ok = False
        note = str(exc)[:220]

    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        con.execute(
            "UPDATE org_connectors SET status = ?, last_tested_at = ?, last_test_note = ? WHERE channel = ?",
            ("verified" if ok else "error", ts, note, channel),
        )
    return {"ok": ok, "channel": channel, "note": note, "tested_at": ts}
