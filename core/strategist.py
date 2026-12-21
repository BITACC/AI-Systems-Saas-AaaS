"""
Conversion-First AI Strategist, Multimodal Video/Image Content Analyzer,
Web Strategy Researcher (Gemini + Google Search Grounding), and Persistent Learning Engine.

HARD SAFETY RULES:
- Maximizes CONVERSION (views/traffic -> clicks/DMs/WhatsApp/RFQs/demos) alongside outreach.
- Strictly OBSERVE, ANALYZE, LEARN, and PROPOSE ONLY.
- NEVER publishes posts, sends emails, or spends ad/production budget without explicit human approval.
- Every externally discovered strategy is logged as a testable 'hypothesis' first and verified against real metrics before promotion.
"""
from __future__ import annotations

import base64
import datetime
import json
import logging
import mimetypes
import os
from pathlib import Path
from typing import Any
import urllib.request

from .aaas_runtime import ActorContext, propose_action
from .config import BusinessConfig, assert_guardrails
from .db import append_handoff, get_conn, init_db, now_iso
from .seo_engine import find_gsc_quick_wins

log = logging.getLogger("growth.strategist")

GEMINI_MODEL = (os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite").strip()


def _openai_synthesize(prompt: str, timeout: int = 45) -> dict[str, Any]:
    """Resilient fallback to OpenAI gpt-4o-mini when Gemini free-tier hits 429/timeout."""
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    if not key:
        return {"status": "not_configured", "error": "Missing OPENAI_API_KEY"}
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps({
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.25,
        }).encode("utf-8"),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        text = raw["choices"][0]["message"]["content"].strip()
        return {"status": "ok", "text": text, "provider": "openai"}
    except Exception as exc:
        log.warning("OpenAI fallback failed: %s", exc)
        return {"status": "error", "error": str(exc)}


def _gemini_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def _gemini_generate(parts: list[dict[str, Any]], use_google_search: bool = False, timeout: int = 60) -> dict[str, Any]:
    """Calls Gemini generateContent REST API with optional Google Search Grounding."""
    key = _gemini_key()
    if not key:
        return {"status": "not_configured", "error": "Missing GEMINI_API_KEY"}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={key}"
    body: dict[str, Any] = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"temperature": 0.25},
    }
    if use_google_search:
        body["tools"] = [{"google_search": {}}]
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        cands = raw.get("candidates") or []
        if not cands:
            return {"status": "empty", "raw": raw}
        text_parts = [p.get("text", "") for p in cands[0].get("content", {}).get("parts", []) if p.get("text")]
        grounding = cands[0].get("groundingMetadata") or {}
        sources = []
        for chunk in grounding.get("groundingChunks") or []:
            web = chunk.get("web") or {}
            if web.get("uri"):
                sources.append({"title": web.get("title", ""), "url": web.get("uri", "")})
        return {"status": "ok", "text": "\n".join(text_parts).strip(), "sources": sources}
    except Exception as exc:
        log.warning("Gemini API call failed: %s", exc)
        return {"status": "error", "error": str(exc)}


def record_learning(
    cfg: BusinessConfig,
    category: str,
    finding: str,
    evidence: str,
    action_change: str,
    status: str = "verified",
    conversion_impact: str = "",
    media_ref: str = "",
    source_url: str = "",
) -> int:
    """Persists a verified marketing learning or testable hypothesis into marketing_learnings."""
    init_db(cfg)
    assert_guardrails(cfg, f"{finding}\n{action_change}")
    ts = now_iso()
    with get_conn(cfg, immediate=True) as con:
        cur = con.execute(
            "INSERT INTO marketing_learnings "
            "(category, status, finding, evidence, action_change, conversion_impact, media_ref, source_url, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (category, status, finding[:600], evidence[:600], action_change[:600], conversion_impact[:300], media_ref[:300], source_url[:500], ts),
        )
        return int(cur.lastrowid)


def analyze_media_asset(
    cfg: BusinessConfig,
    file_path: str | Path,
    metrics: dict[str, Any] | None = None,
    save_learning: bool = True,
) -> dict[str, Any]:
    """
    Multimodal Video (.mp4/.mov/.webm) & Image (.jpg/.png/.webp) performance analyzer using Gemini.
    Correlates visual/audio creative elements (0-1.5s hook, captions, pacing, CTA, conversion friction)
    against actual performance metrics to learn WHY content succeeded or failed.
    """
    p = Path(file_path)
    if not p.exists() or not p.is_file():
        return {"status": "error", "error": f"File not found: {p}"}

    mime, _ = mimetypes.guess_type(str(p))
    if not mime:
        ext = p.suffix.lower()
        mime = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}.get(ext, "application/octet-stream")

    size_bytes = p.stat().st_size
    if size_bytes > 18 * 1024 * 1024:
        return {"status": "error", "error": f"File is {size_bytes // (1024*1024)} MB (inline limit 18 MB). Compress or trim before analysis."}

    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    metrics_str = json.dumps(metrics or {}, ensure_ascii=False)
    prompt = (
        f"You are the conversion-focused Chief Marketing Strategist for {cfg.name} ({cfg.business_model}, {cfg.website}).\n"
        f"Primary goal: MAXIMIZE CONVERSION (views -> clicks / DMs / WhatsApp / RFQs / demos), not vanity views.\n"
        f"Observed performance metrics for this asset: {metrics_str}\n"
        f"Forbidden public terms (never include): {cfg.forbidden_public_terms}\n"
        f"Analyze this {'video (watch visuals AND listen to audio)' if mime.startswith('video/') else 'image'} concisely:\n"
        "1. HOOK (0-1.5s or instant visual stop-scroll): What grabs or loses attention?\n"
        "2. CLARITY & CAPTIONS: Are visuals, safe zones, and text/captions mobile-readable?\n"
        "3. CONVERSION CTA & FRICTION: Is there a clear, low-friction next step (WhatsApp, catalogue, demo, comment trigger)?\n"
        "4. WHY IT WON OR FAILED: Connect creative elements directly to the observed metrics (or flag if metrics are missing).\n"
        "5. EXACT ACTION CHANGE: One concrete rule to apply to the next creative.\n"
        "Return strict JSON with keys: finding, evidence, action_change, conversion_impact, verdict (winner|underperformer|needs_test)."
    )

    res = _gemini_generate(
        parts=[
            {"inline_data": {"mime_type": mime, "data": b64}},
            {"text": prompt},
        ],
        use_google_search=False,
        timeout=90,
    )
    if res.get("status") != "ok":
        return res

    raw_text = res["text"]
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    parsed: dict[str, Any] = {}
    try:
        parsed = json.loads(cleaned)
    except Exception:
        parsed = {
            "finding": raw_text[:500],
            "evidence": f"Asset {p.name}; metrics={metrics_str}",
            "action_change": "Apply multimodal review feedback to next creative.",
            "conversion_impact": "Needs A/B validation",
            "verdict": "needs_test",
        }

    learning_id = None
    if save_learning:
        cat = "social_video" if mime.startswith("video/") else "social_image"
        learning_id = record_learning(
            cfg,
            category=cat,
            finding=str(parsed.get("finding") or raw_text[:400]),
            evidence=str(parsed.get("evidence") or f"Multimodal review of {p.name}; metrics={metrics_str}"),
            action_change=str(parsed.get("action_change") or "Apply creative fix on next post"),
            status="verified" if metrics else "hypothesis",
            conversion_impact=str(parsed.get("conversion_impact") or ""),
            media_ref=str(p),
        )
    return {"status": "ok", "file": str(p), "learning_id": learning_id, "analysis": parsed}


def research_external_strategies(cfg: BusinessConfig, focus_area: str = "") -> dict[str, Any]:
    """
    Uses Gemini + live Google Search Grounding to find proven, high-conversion B2B marketing & social
    strategies from the internet, strictly framed as controlled hypotheses to test carefully.
    """
    focus = focus_area.strip() or (
        "B2B specialty fertilizer & agricultural input export video Shorts/Reels conversion to WhatsApp/RFQ in MENA and Maghreb"
        if cfg.business_model == "b2b_physical_export"
        else "Enterprise DeepTech & industrial AI consultancy LinkedIn/SEO conversion optimization to qualified demos"
    )
    prompt = (
        f"Search the web for 3 concrete, proven, data-backed marketing and conversion strategies relevant to: {focus}.\n"
        f"Business: {cfg.name} ({cfg.website}). Excluded countries: {cfg.excluded_countries}. Forbidden terms: {cfg.forbidden_public_terms}.\n"
        "Focus strictly on MAXIMIZING CONVERSION (views/traffic -> WhatsApp inquiries, RFQs, qualified demo bookings) and retention.\n"
        "For each of the 3 strategies, output:\n"
        "- Strategy name\n"
        "- Why it works (with observed benchmark or source)\n"
        "- Small, low-risk pilot test we can run for 7 days to validate it before scaling\n"
        "- Primary conversion metric to judge pass/fail\n"
        "Keep the entire response concise (under 250 words)."
    )
    return _gemini_generate(parts=[{"text": prompt}], use_google_search=True, timeout=60)


def compute_conversion_funnel(cfg: BusinessConfig) -> dict[str, Any]:
    """Computes live conversion ratios across Social, GSC, CRO, and B2B CRM."""
    init_db(cfg)
    funnel: dict[str, Any] = {"business": cfg.slug, "date": datetime.date.today().isoformat()}
    with get_conn(cfg) as con:
        sp = con.execute(
            "SELECT COUNT(*) AS posts, COALESCE(SUM(impressions),0) AS impr, "
            "COALESCE(SUM(clicks),0) AS clicks, COALESCE(SUM(conversions),0) AS conv "
            "FROM social_posts"
        ).fetchone()
        funnel["social_posts"] = {
            "total": int(sp["posts"]),
            "impressions": int(sp["impr"]),
            "clicks": int(sp["clicks"]),
            "conversions": int(sp["conv"]),
            "ctr_pct": round((sp["clicks"] / sp["impr"] * 100.0), 2) if sp["impr"] else 0.0,
        }
        sm = con.execute(
            "SELECT platform, COUNT(*) AS rows, COALESCE(SUM(views),0) AS views, "
            "COALESCE(SUM(engagements),0) AS eng, COALESCE(SUM(whatsapp_clicks),0) AS wa "
            "FROM social_metrics GROUP BY platform"
        ).fetchall()
        funnel["social_metrics_by_platform"] = [dict(r) for r in sm]

        stages = {
            (r["stage"] or "Unknown"): int(r["c"])
            for r in con.execute("SELECT stage, COUNT(*) AS c FROM prospects GROUP BY stage").fetchall()
        }
        contacted_plus = sum(v for k, v in stages.items() if k not in {"New", "Drafted", "Bounced"})
        replied_plus = sum(v for k, v in stages.items() if k in {"Replied", "Responded", "Quoted", "RFQ", "Discovery", "Proposal", "Won"})
        funnel["crm"] = {
            "stages": stages,
            "contacted_or_further": contacted_plus,
            "replied_or_further": replied_plus,
            "reply_rate_pct": round((replied_plus / contacted_plus * 100.0), 2) if contacted_plus else 0.0,
        }

        cro = [dict(r) for r in con.execute("SELECT name, status, primary_metric, baseline_value, variant_value FROM cro_experiments ORDER BY id DESC LIMIT 5").fetchall()]
        funnel["cro_experiments"] = cro

        prior_learnings = [
            dict(r)
            for r in con.execute(
                "SELECT id, category, status, finding, action_change, created_at FROM marketing_learnings ORDER BY id DESC LIMIT 10"
            ).fetchall()
        ]
        funnel["prior_learnings"] = prior_learnings

    funnel["top_gsc_quick_wins"] = find_gsc_quick_wins(cfg)[:5]
    return funnel


def run_weekly_strategy_review(
    cfg: BusinessConfig,
    include_web_research: bool = True,
    media_paths: list[str] | None = None,
    queue_proposals: bool = True,
) -> dict[str, Any]:
    """
    Runs the full Observe -> Analyze -> Research -> Learn -> Propose weekly conversion review.
    Strictly NEVER sends emails or publishes posts; queues proposals for human approval only.
    """
    funnel = compute_conversion_funnel(cfg)
    media_reviews: list[dict[str, Any]] = []
    for mp in (media_paths or []):
        media_reviews.append(analyze_media_asset(cfg, mp, save_learning=True))

    web_research = research_external_strategies(cfg) if include_web_research else {"status": "skipped"}

    synth_prompt = (
        f"You are the Conversion-First Weekly AI Growth Strategist for {cfg.name} ({cfg.business_model}, {cfg.website}).\n"
        f"Primary aim: MAXIMIZE CONVERSION (views/traffic -> WhatsApp/DMs/RFQs/demos) alongside B2B outreach.\n"
        f"Forbidden public terms: {cfg.forbidden_public_terms}. Excluded countries: {cfg.excluded_countries}.\n\n"
        f"LIVE FUNNEL & PRIOR LEARNINGS:\n{json.dumps(funnel, default=str)[:4500]}\n\n"
        f"EXTERNAL WEB STRATEGY RESEARCH (hypotheses to test carefully):\n{web_research.get('text', 'N/A')[:1800]}\n\n"
        "Produce a crisp JSON object with:\n"
        "1. executive_summary: 3-4 bullet points on what is converting, what is leaking, and what changed.\n"
        "2. new_learnings: array of 1-3 objects {category, status ('verified'|'hypothesis'), finding, evidence, action_change, conversion_impact}.\n"
        "3. next_week_proposal: object {platform, format, language, title, copy, rationale} for ONE highest-conversion next test post to queue in the Approval Inbox.\n"
        "Never invent numbers not present in the funnel data."
    )
    ai_res = _gemini_generate(parts=[{"text": synth_prompt}], use_google_search=False, timeout=45)
    if ai_res.get("status") != "ok":
        log.info("Gemini synthesis unavailable (%s); falling back to OpenAI.", ai_res.get("error", ai_res.get("status")))
        ai_res = _openai_synthesize(synth_prompt, timeout=45)

    saved_learning_ids: list[int] = []
    proposal_id = None
    summary_text = ""

    if ai_res.get("status") == "ok":
        cleaned = ai_res["text"].strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.lower().startswith("json"):
                cleaned = cleaned[4:].strip()
        try:
            plan = json.loads(cleaned)
        except Exception:
            plan = {"executive_summary": ai_res["text"][:1000], "new_learnings": [], "next_week_proposal": None}

        summary_text = (
            "\n".join(plan["executive_summary"])
            if isinstance(plan.get("executive_summary"), list)
            else str(plan.get("executive_summary") or "")
        )
        for item in (plan.get("new_learnings") or [])[:3]:
            try:
                lid = record_learning(
                    cfg,
                    category=str(item.get("category") or "conversion_cro"),
                    status=str(item.get("status") or "hypothesis"),
                    finding=str(item.get("finding") or ""),
                    evidence=str(item.get("evidence") or "Weekly funnel analysis"),
                    action_change=str(item.get("action_change") or ""),
                    conversion_impact=str(item.get("conversion_impact") or ""),
                )
                saved_learning_ids.append(lid)
            except Exception as exc:
                log.warning("Skipped learning due to guardrail/validation: %s", exc)

        prop = plan.get("next_week_proposal")
        if queue_proposals and isinstance(prop, dict) and prop.get("title"):
            week_key = datetime.date.today().strftime("%Y-W%W")
            try:
                prow = propose_action(
                    cfg,
                    ActorContext(tenant_id=cfg.slug, actor_id="weekly-strategist", role="collaborator"),
                    tool_name="queue_social_post",
                    payload={
                        "platform": prop.get("platform", "YouTube"),
                        "format": prop.get("format", "Short/Reel"),
                        "language": prop.get("language", "AR" if cfg.slug == "golden_leopard" else "EN"),
                        "title": prop.get("title"),
                        "copy": prop.get("copy", prop.get("rationale", "")),
                    },
                    idempotency_key=f"weekly-strategist-{cfg.slug}-{week_key}",
                    summary=f"Weekly conversion-optimized test proposal: {prop.get('title')}",
                )
                proposal_id = prow.get("id")
            except Exception as exc:
                log.warning("Could not queue weekly proposal for %s: %s", cfg.slug, exc)
    else:
        summary_text = (
            f"Weekly conversion snapshot ({cfg.name}): "
            f"CRM reply rate {funnel['crm']['reply_rate_pct']}% ({funnel['crm']['replied_or_further']}/{funnel['crm']['contacted_or_further']}), "
            f"Social CTR {funnel['social_posts']['ctr_pct']}%, GSC quick wins: {len(funnel['top_gsc_quick_wins'])}."
        )

    append_handoff(
        cfg,
        f"Weekly AI Strategy & Conversion Review completed: {len(saved_learning_ids)} learnings saved, "
        f"proposal_id={proposal_id}, web_research={web_research.get('status')}.",
    )
    return {
        "business": cfg.slug,
        "date": datetime.date.today().isoformat(),
        "funnel": funnel,
        "web_research_status": web_research.get("status"),
        "web_sources": web_research.get("sources", [])[:5],
        "media_reviews_count": len(media_reviews),
        "saved_learning_ids": saved_learning_ids,
        "proposal_id": proposal_id,
        "summary": summary_text,
    }
