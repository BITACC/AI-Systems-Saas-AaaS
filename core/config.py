"""
Multi-business configuration loader and hard guardrail enforcer.
Each business lives in businesses/<slug>/business.yaml with its own:
- business_model (e.g., deeptech_consultancy_software vs b2b_physical_export)
- active_modules (controls which pillars/tabs are active)
- guardrails (forbidden public terms, excluded countries, confidentiality rules)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
BUSINESSES_DIR = ROOT_DIR / "businesses"
CLAUDE_SEO_DIR = Path(r"D:\SPG\Website\claude-seo")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


@dataclass
class BusinessConfig:
    slug: str
    name: str
    legal_name: str
    business_model: str
    website: str
    website_repo: str
    email: str
    location: str
    positioning: str
    target_audience: list[str]
    tone_of_voice: str
    conversion_model: str
    active_modules: list[str]
    db_path: Path
    handoff_path: Path
    forbidden_public_terms: list[str] = field(default_factory=list)
    excluded_countries: list[str] = field(default_factory=list)
    social_channels: dict[str, str] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


def list_businesses() -> list[str]:
    if not BUSINESSES_DIR.exists():
        return []
    return sorted(
        p.name
        for p in BUSINESSES_DIR.iterdir()
        if p.is_dir() and not p.name.startswith("_") and (p / "business.yaml").exists()
    )


def load_business(slug: str) -> BusinessConfig:
    if not isinstance(slug, str) or not SLUG_RE.match(slug) or slug.startswith("_"):
        raise ValueError(f"Invalid business slug: '{slug}'")
    base = BUSINESSES_DIR.resolve()
    cfg_path = (BUSINESSES_DIR / slug / "business.yaml").resolve()
    if not cfg_path.is_relative_to(base) or not cfg_path.exists():
        raise FileNotFoundError(
            f"Business '{slug}' not found. Available: {list_businesses()}"
        )
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    biz_dir = cfg_path.parent
    db_override = data.get("db_path")
    if db_override and Path(db_override).exists():
        db_path = Path(db_override)
    elif (biz_dir / "data" / f"{slug}.db").exists():
        db_path = biz_dir / "data" / f"{slug}.db"
    else:
        db_path = biz_dir / "data" / "growth.db"
    handoff_override = data.get("handoff_path")
    handoff_path = Path(handoff_override) if (handoff_override and Path(handoff_override).exists()) else (biz_dir / "data" / "HANDOFF.md")

    guardrails = data.get("guardrails") or {}
    return BusinessConfig(
        slug=slug,
        name=data.get("name", slug),
        legal_name=data.get("legal_name", data.get("name", slug)),
        business_model=data.get("business_model", "generic"),
        website=data.get("website", ""),
        website_repo=data.get("website_repo", ""),
        email=data.get("email", ""),
        location=data.get("location", ""),
        positioning=data.get("positioning", ""),
        target_audience=data.get("target_audience") or [],
        tone_of_voice=data.get("tone_of_voice", ""),
        conversion_model=data.get("conversion_model", ""),
        active_modules=data.get("active_modules") or [],
        db_path=db_path,
        handoff_path=handoff_path,
        forbidden_public_terms=[t.lower() for t in (guardrails.get("forbidden_public_terms") or [])],
        excluded_countries=[c.lower() for c in (guardrails.get("excluded_countries") or [])],
        social_channels=data.get("social_channels") or {},
        raw=data,
    )


def create_business(
    slug: str,
    name: str,
    business_model: str = "deeptech_consultancy_software",
    website: str = "",
    email: str = "",
    location: str = "",
    tone_of_voice: str = "Executive, concise, evidence-led",
    forbidden_public_terms: list[str] | None = None,
    excluded_countries: list[str] | None = None,
    active_modules: list[str] | None = None,
) -> BusinessConfig:
    """Safely creates a new isolated organization directory and business.yaml."""
    clean_slug = (slug or "").strip().lower()
    if not SLUG_RE.match(clean_slug) or clean_slug.startswith("_"):
        raise ValueError("Slug must start with a letter/digit and contain only lowercase a-z, 0-9, _ or -")
    base = BUSINESSES_DIR.resolve()
    biz_dir = (BUSINESSES_DIR / clean_slug).resolve()
    if not biz_dir.is_relative_to(base):
        raise ValueError("Invalid organization slug path")
    cfg_path = biz_dir / "business.yaml"
    if cfg_path.exists():
        raise FileExistsError(f"Organization '{clean_slug}' already exists")
    (biz_dir / "data").mkdir(parents=True, exist_ok=True)
    doc = {
        "name": (name or clean_slug).strip(),
        "legal_name": (name or clean_slug).strip(),
        "business_model": (business_model or "generic").strip(),
        "website": (website or "").strip(),
        "email": (email or "").strip(),
        "location": (location or "").strip(),
        "tone_of_voice": (tone_of_voice or "Executive, concise").strip(),
        "active_modules": active_modules or ["seo_geo", "search_console_ga4", "cro", "content", "social", "crm"],
        "guardrails": {
            "forbidden_public_terms": [t.strip() for t in (forbidden_public_terms or []) if t.strip()],
            "excluded_countries": [c.strip() for c in (excluded_countries or []) if c.strip()],
        },
    }
    cfg_path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return load_business(clean_slug)


def assert_guardrails(cfg: BusinessConfig, text: str, country: str = "") -> None:
    """Hard gate: blocks forbidden public terms (e.g. OEMs, internal solver libraries, unverified claims) and excluded countries."""
    lower_text = (text or "").lower()
    for term in cfg.forbidden_public_terms:
        if term and term in lower_text:
            raise ValueError(
                f"GUARDRAIL BLOCK [{cfg.slug}]: Forbidden public term '{term}' detected in outbound/public content!"
            )
    if country and country.strip().lower() in cfg.excluded_countries:
        raise ValueError(
            f"GUARDRAIL BLOCK [{cfg.slug}]: Country '{country}' is strictly excluded by business policy!"
        )
