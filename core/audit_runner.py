"""
Automated Technical SEO, Schema, & AI-Search (GEO) Live Audit Runner.
- Crawls the business's live website: robots.txt, sitemap.xml, llms.txt, homepage, and key routes
- Checks HTTP status, title length, meta description, H1 count, canonical tag, JSON-LD schema, OpenGraph
- Logs newly discovered actionable issues directly into seo_audits (deduplicated)
- Compatible with D:\SPG\Website\claude-seo workflows.
"""
from __future__ import annotations

import datetime
import re
from urllib.parse import urljoin
import requests
from .config import BusinessConfig
from .db import get_conn, now_iso, append_handoff

HEADERS = {"User-Agent": "SPG-Growth-SEO-Auditor/1.0 (+https://www.predictim-globe.com)"}


def _log_issue_dedup(cfg: BusinessConfig, category: str, page_url: str, issue: str, impact: str, rec: str, check: str) -> bool:
    with get_conn(cfg) as con:
        exists = con.execute(
            "SELECT id FROM seo_audits WHERE page_url=? AND issue=? AND status IN ('Open','In Progress')",
            (page_url, issue),
        ).fetchone()
        if exists:
            return False
        con.execute(
            """
            INSERT INTO seo_audits (audit_date, category, page_url, issue, impact, recommendation, verification_check, status, owner, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Open', 'Auto-Auditor', ?)
            """,
            (datetime.date.today().isoformat(), category, page_url, issue, impact, rec, check, now_iso()),
        )
        con.commit()
        return True


def run_live_seo_audit(cfg: BusinessConfig, extra_paths: list[str] | None = None) -> dict:
    base = cfg.website.rstrip("/")
    if not base:
        return {"status": "error", "message": "No website configured in business.yaml"}

    findings = []
    added = 0

    # 1. Check robots.txt, sitemap.xml, llms.txt
    for path, cat, impact, rec in [
        ("/robots.txt", "Technical", "High", "Publish a clean robots.txt allowing search/AI crawlers and pointing to sitemap.xml."),
        ("/sitemap.xml", "Technical", "Critical", "Publish an up-to-date XML sitemap listing all commercial, product, and blog URLs."),
        ("/llms.txt", "GEO/AI-Search", "High", "Publish /llms.txt summarizing verified products, positioning, and canonical URLs for AI search engines."),
    ]:
        url = base + path
        try:
            r = requests.get(url, headers=HEADERS, timeout=12)
            ok = r.status_code == 200 and len(r.text.strip()) > 20
        except Exception as e:
            ok = False
            r = None
            findings.append(f"ERROR {url}: {e}")
        if not ok:
            code = r.status_code if r is not None else "unreachable"
            issue = f"Missing or invalid {path} (HTTP {code})"
            if _log_issue_dedup(cfg, cat, url, issue, impact, rec, f"GET {url} returns HTTP 200 with valid content"):
                added += 1
            findings.append(f"FAIL {url} -> HTTP {code}")
        else:
            findings.append(f"OK {url} ({len(r.text):,} bytes)")

    # 2. Audit homepage + configured key pages
    paths = ["/"] + (extra_paths or cfg.raw.get("audit_paths") or [])
    seen = set()
    for p in paths:
        url = p if p.startswith("http") else urljoin(base + "/", p.lstrip("/"))
        if url in seen:
            continue
        seen.add(url)
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            html = r.text
            if r.status_code >= 400:
                issue = f"Page returned HTTP {r.status_code}"
                if _log_issue_dedup(cfg, "Technical", url, issue, "Critical", "Fix broken route or add 301 redirect.", f"GET {url} returns HTTP 200"):
                    added += 1
                findings.append(f"FAIL {url} -> HTTP {r.status_code}")
                continue

            title_m = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
            title = re.sub(r"\s+", " ", title_m.group(1)).strip() if title_m else ""
            meta_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', html, re.I | re.S)
            meta = meta_m.group(1).strip() if meta_m else ""
            h1s = re.findall(r"<h1\b[^>]*>", html, re.I)
            has_canonical = bool(re.search(r'<link[^>]+rel=["\']canonical["\']', html, re.I))
            has_schema = "application/ld+json" in html.lower()
            has_og = 'property="og:title"' in html.lower() or "property='og:title'" in html.lower()

            if not title or len(title) < 25 or len(title) > 68:
                if _log_issue_dedup(cfg, "On-Page", url, f"Suboptimal <title> length ({len(title)} chars): '{title[:60]}'", "High", "Rewrite title to 45–60 chars targeting primary commercial keyword.", "Title length 45–60 chars in HTML source"):
                    added += 1
            if not meta or len(meta) < 80 or len(meta) > 165:
                if _log_issue_dedup(cfg, "On-Page", url, f"Missing or suboptimal meta description ({len(meta)} chars)", "High", "Write a compelling 135–155 char value-led meta description to improve GSC CTR.", "Meta description 135–155 chars in HTML source"):
                    added += 1
            if len(h1s) != 1:
                if _log_issue_dedup(cfg, "On-Page", url, f"Found {len(h1s)} <h1> tags (expected exactly 1)", "Medium", "Use exactly one clear primary H1 matching search intent.", "Exactly 1 <h1> tag on page"):
                    added += 1
            if not has_canonical:
                if _log_issue_dedup(cfg, "Technical", url, "Missing <link rel='canonical'> tag", "High", "Add self-referencing canonical URL to prevent duplicate indexing.", "Canonical tag present in <head>"):
                    added += 1
            if not has_schema:
                if _log_issue_dedup(cfg, "Schema", url, "No JSON-LD structured data (application/ld+json) detected", "High", "Add validated Schema.org JSON-LD (Organization / SoftwareApplication / FAQPage).", "Google Rich Results Test detects valid JSON-LD"):
                    added += 1
            if not has_og:
                if _log_issue_dedup(cfg, "Social-SEO", url, "Missing OpenGraph (og:title) tags for LinkedIn/social link previews", "Medium", "Add og:title, og:description, and og:image tags.", "LinkedIn Post Inspector renders rich preview card"):
                    added += 1

            findings.append(f"AUDITED {url} | HTTP {r.status_code} | title={len(title)}c | meta={len(meta)}c | h1={len(h1s)} | canonical={has_canonical} | schema={has_schema}")
        except Exception as e:
            findings.append(f"ERROR {url}: {e}")

    append_handoff(cfg, f"Live SEO/GEO audit completed on {base}: {len(seen)} pages checked, {added} new issues logged.")
    return {"status": "ok", "website": base, "pages_checked": len(seen), "new_issues_logged": added, "findings": findings}
