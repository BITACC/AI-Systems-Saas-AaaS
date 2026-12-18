"""
Multi-Platform Social Media API Publisher (Meta Graph API + LinkedIn API + YouTube).
- Enforces per-business guardrails (assert_guardrails) BEFORE any post goes out
- Reads credentials from .env (META_PAGE_ACCESS_TOKEN, META_PAGE_ID, META_IG_USER_ID, LINKEDIN_ACCESS_TOKEN, LINKEDIN_ORG_URN)
- Updates social_posts table status automatically upon scheduling/publishing.
"""
from __future__ import annotations

import os
import requests
from .config import BusinessConfig, assert_guardrails
from .db import get_conn, now_iso, append_handoff


def publish_linkedin_post(cfg: BusinessConfig, post_id: int, text: str, dry_run: bool = True) -> dict:
    assert_guardrails(cfg, text)
    if dry_run:
        return {"status": "dry_run_ok", "platform": "LinkedIn", "post_id": post_id}

    token = os.getenv(f"{cfg.slug.upper()}_LINKEDIN_TOKEN") or os.getenv("LINKEDIN_ACCESS_TOKEN", "")
    org_urn = os.getenv(f"{cfg.slug.upper()}_LINKEDIN_ORG_URN") or os.getenv("LINKEDIN_ORG_URN", "")
    if not token or not org_urn:
        return {"status": "not_configured", "message": "Set LINKEDIN_ACCESS_TOKEN and LINKEDIN_ORG_URN in .env"}

    r = requests.post(
        "https://api.linkedin.com/v2/ugcPosts",
        headers={"Authorization": f"Bearer {token}", "X-Restli-Protocol-Version": "2.0.0", "Content-Type": "application/json"},
        json={
            "author": org_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": text},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        },
        timeout=30,
    )
    if r.status_code not in (200, 201):
        return {"status": "error", "http": r.status_code, "detail": r.text[:300]}

    with get_conn(cfg) as con:
        con.execute("UPDATE social_posts SET status='Published', updated_at=? WHERE id=?", (now_iso(), post_id))
        con.commit()
    append_handoff(cfg, f"Published LinkedIn post #{post_id} via API.")
    return {"status": "published", "platform": "LinkedIn", "post_id": post_id, "api_id": r.headers.get("x-restli-id", "")}


def publish_meta_reel(cfg: BusinessConfig, post_id: int, caption: str, public_video_url: str, dry_run: bool = True) -> dict:
    assert_guardrails(cfg, caption)
    if dry_run:
        return {"status": "dry_run_ok", "platform": "Instagram/Facebook", "post_id": post_id}

    token = os.getenv(f"{cfg.slug.upper()}_META_TOKEN") or os.getenv("META_PAGE_ACCESS_TOKEN", "")
    ig_id = os.getenv(f"{cfg.slug.upper()}_META_IG_ID") or os.getenv("META_IG_USER_ID", "")
    if not token or not ig_id:
        return {"status": "not_configured", "message": "Set META_PAGE_ACCESS_TOKEN and META_IG_USER_ID in .env"}

    # Step 1: Create IG Reels media container
    c = requests.post(
        f"https://graph.facebook.com/v21.0/{ig_id}/media",
        data={"media_type": "REELS", "video_url": public_video_url, "caption": caption, "access_token": token},
        timeout=30,
    ).json()
    if "id" not in c:
        return {"status": "error", "detail": c}
    return {"status": "container_created", "creation_id": c["id"], "note": "Poll container status then call /media_publish"}
