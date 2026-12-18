"""
Shared, guardrail-enforced outbound messaging engine.
Works for BOTH:
- DeepTech Consultancy ABM (1-to-1 executive outreach, RFP follow-ups, technical briefing invites)
- B2B Product Export (localized distributor outreach with inline CID signature)
Enforces per-business forbidden_public_terms and excluded_countries BEFORE sending anything.
"""
from __future__ import annotations

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from .config import BusinessConfig, assert_guardrails
from .db import get_conn, now_iso, append_handoff


def send_guarded_email(
    cfg: BusinessConfig,
    to_addr: str,
    subject: str,
    plain_body: str,
    html_body: str = "",
    country: str = "",
    prospect_id: int | None = None,
    dry_run: bool = True,
) -> dict:
    # Hard guardrail check BEFORE touching SMTP
    assert_guardrails(cfg, f"{subject}\n{plain_body}\n{html_body}", country=country)

    if dry_run:
        return {"status": "dry_run_ok", "to": to_addr, "subject": subject, "business": cfg.slug}

    host = os.getenv(f"{cfg.slug.upper()}_SMTP_HOST") or os.getenv("SMTP_HOST", "smtp.hostinger.com")
    port = int(os.getenv(f"{cfg.slug.upper()}_SMTP_PORT") or os.getenv("SMTP_PORT", "465"))
    user = os.getenv(f"{cfg.slug.upper()}_SMTP_USER") or cfg.email
    pw = os.getenv(f"{cfg.slug.upper()}_SMTP_PASS") or os.getenv("SMTP_PASS", "")
    if not pw:
        raise RuntimeError(f"Missing SMTP password env var for business '{cfg.slug}'")

    msg = MIMEMultipart("alternative")
    msg["From"] = f"{cfg.name} <{user}>"
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.attach(MIMEText(plain_body, "plain", "utf-8"))
    if html_body:
        msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL(host, port, timeout=30) as srv:
        srv.login(user, pw)
        srv.sendmail(user, [to_addr, user], msg.as_string())

    with get_conn(cfg) as con:
        con.execute(
            "INSERT INTO interactions (prospect_id, channel, direction, subject, body, agent_model, created_at) VALUES (?, 'Email', 'outbound', ?, ?, 'growth-engine', ?)",
            (prospect_id, subject, plain_body[:1000], now_iso()),
        )
        con.commit()
    append_handoff(cfg, f"Sent email to {to_addr}: {subject}")
    return {"status": "sent", "to": to_addr, "subject": subject}
