"""
Seed SPG / Predictim Globe's initial 6-pillar growth database inside:
  D:\SPG\AI Systems\Business Growth\businesses\spg\data\growth.db
Also automatically imports existing Google Search Console CSVs if present.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from core.config import load_business
from core.db import get_conn, init_db, now_iso, append_handoff
from core.seo_engine import import_gsc_csv

GSC_EXPORT_DIR = Path(r"D:\SPG\Website\https___www.predictim-globe.com_-Performance-on-Search-2026-07-14")


def seed() -> None:
    cfg = load_business("spg")
    init_db(cfg)
    ts = now_iso()

    with get_conn(cfg) as con:
        if con.execute("SELECT count(*) FROM seo_audits").fetchone()[0] == 0:
            seo_rows = [
                ("2026-12-16", "Technical", "https://www.predictim-globe.com/", "Verify canonical tags, XML sitemap coverage, and robots.txt for new /demo?type=agent and product routes", "Critical", "Run claude-seo full technical crawl + verify all product & demo routes return 200 and appear in sitemap.xml", "GSC Coverage shows 0 Excluded/Soft-404 on core commercial pages", "Open", "AI-Growth", ts),
                ("2026-12-16", "Schema", "https://www.predictim-globe.com/", "Deploy Organization + SoftwareApplication + FAQPage JSON-LD across homepage and product pages (Routing, Stowage, GenOR-Twin, Cyber Range)", "High", "Add validated JSON-LD strictly matching verified public claims (no unverified ratings or unshipped features)", "Google Rich Results Test passes with 0 errors", "Open", "AI-Growth", ts),
                ("2026-12-16", "GEO/AI-Search", "https://www.predictim-globe.com/llms.txt", "Publish evidence-backed /llms.txt and question-based citable technical sections for AI search engines (ChatGPT, Perplexity, Gemini)", "High", "Structure product pages with crisp problem -> mathematical constraint -> human-approval workflow answers", "Brand & products cited accurately in AI search queries for industrial decision intelligence", "Open", "AI-Growth", ts),
                ("2026-12-16", "On-Page", "https://www.predictim-globe.com/demo?type=agent", "Optimize title tag, meta description, and H1 for high-intent commercial searches (autonomous routing agent, container stowage optimization)", "High", "Align H1/title with 'Autonomous Decision Intelligence Demo — Delivery Routing & Vessel Stowage'", "GSC CTR on /demo increases above 4% within 30 days", "Open", "AI-Growth", ts),
                ("2026-12-16", "Internal-Links", "https://www.predictim-globe.com/products", "Build hub-and-spoke internal links connecting every product page (Routing, Packer, Stowage, OPTIA, GenOR-Twin, ARGUS) to /demo?type=agent", "Medium", "Add contextual 'See the agent handle a live disruption' internal links from every relevant product page", "100% of logistics & maritime pages link to /demo within 2 clicks from home", "Open", "AI-Growth", ts),
            ]
            con.executemany(
                "INSERT INTO seo_audits (audit_date,category,page_url,issue,impact,recommendation,verification_check,status,owner,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                seo_rows,
            )

        if con.execute("SELECT count(*) FROM cro_experiments").fetchone()[0] == 0:
            cro_rows = [
                ("Evidence-Led Hero CTA Test", "/", "Hero/Hook", "Technical buyers convert higher when invited to inspect a live disruption demo before booking a sales call.", "Compare 'See our agents at work' (/demo?type=agent) vs 'Request an engineering briefing' primary CTA placement.", "Homepage-to-Demo Click Rate (%)", None, None, "Planned", None, None, "Aligned with Blueprint 01-CORPORATE-STRATEGY evidence-led conversion mandate.", ts),
                ("Post-Demo Engineer Qualification Gate", "/demo?type=agent", "Demo Engagement", "After watching the agent repair a broken delivery day or vessel stowage shift, visitors have peak intent to scope their own constraints.", "Add a crisp 3-field inline qualification bar ('Your operation type / Biggest disruption / Work email') right below the plain-vs-agent score comparison.", "Demo-to-Qualified-Inquiry CVR (%)", None, None, "Planned", None, None, "Never gate the demo itself — place qualification after value is proven.", ts),
                ("Data Sovereignty & On-Premise Trust Strip", "/products/*", "Lead Capture", "Enterprise CTOs & critical infrastructure directors hesitate on cloud AI due to data sovereignty concerns.", "Add a concise 'Offline-Capable • On-Premise Deployment • Human-Approved Decisions' trust strip beside every product inquiry form.", "Product Page Inquiry Conversion Rate (%)", None, None, "Planned", None, None, "Matches 06-SECURITY-GOVERNANCE positioning.", ts),
            ]
            con.executemany(
                "INSERT INTO cro_experiments (name,page_url,funnel_stage,hypothesis,change_summary,primary_metric,baseline_value,variant_value,status,started_at,ended_at,notes,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                cro_rows,
            )

        if con.execute("SELECT count(*) FROM content_pipeline").fetchone()[0] == 0:
            content_rows = [
                ("Why Industrial AI Needs Mathematical Solvers, Not Just LLMs", "Technical Article", "decision intelligence mathematical optimization AI agents", "CTOs & VPs of Engineering", "/insights/mathematical-solvers-and-ai-agents", "Technical-Evaluation", "Try the live Routing Agent Demo", "Briefed", "2026-12-22", "", "Core category-defining pillar piece explaining GenOR-Twin / ARGUS architecture.", ts),
                ("When a Delivery Van Breaks Down at 10:15: Plain Re-Optimization vs. Constraint-Checked Repair", "Demo Guide", "dynamic vehicle routing disruption repair optimization", "VPs of Logistics & Fleet Operations", "/insights/delivery-disruption-agent-repair", "Commercial", "Run the interactive Delivery Day Demo", "Idea", "2026-12-29", "", "Directly mirrors AgentDayDemo.tsx evidence-led conversion flow.", ts),
                ("Container & Tanker Stowage Under Late-Truck Disruptions: Balancing Stability, Draft & Crane Moves", "Technical Article", "container vessel stowage optimization software", "Port & Maritime Operations Directors", "/insights/vessel-stowage-disruption-intelligence", "Commercial", "Inspect Vessel Stowage Agent Demo", "Idea", "2027-01-05", "", "Targets high-value maritime & terminal accounts.", ts),
                ("Sovereign Industrial AI: Deploying Decision Agents Entirely On-Premise", "Whitepaper", "on-premise sovereign AI agents industrial operations", "CISOs, CTOs & Critical Infrastructure Leaders", "/insights/sovereign-on-premise-decision-agents", "Technical-Evaluation", "Book a 20-min Architecture Review", "Idea", "2027-01-12", "", "Addresses enterprise security & Cyber Range crossover audience.", ts),
            ]
            con.executemany(
                "INSERT INTO content_pipeline (title,content_type,target_keyword,target_audience,target_url,search_intent,cta_goal,status,scheduled_date,file_path,notes,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                content_rows,
            )

        if con.execute("SELECT count(*) FROM social_posts").fetchone()[0] == 0:
            social_rows = [
                ("LinkedIn", "Native PDF", "EN", "Why LLMs Alone Fail in Industrial Operations (And How Constraint-Checked Agents Fix It)", "", "", "2026-12-18 09:00", "Planned", 0, 0, 0, ts),
                ("LinkedIn", "Demo Video", "EN", "60-Second Screen Recording: Delivery Van Breaks Down Mid-Shift — Plain Optimizer vs. Predictim Agent", "", "", "2026-12-23 09:00", "Planned", 0, 0, 0, ts),
                ("LinkedIn", "Technical Post", "EN", "Vessel Stowage: How One Late Container Weight Correction Cascades Across Draft, Trim & GM", "", "", "2026-12-30 09:00", "Planned", 0, 0, 0, ts),
            ]
            con.executemany(
                "INSERT INTO social_posts (platform,format,language,title,copy,asset_path,scheduled_at,status,impressions,clicks,conversions,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                social_rows,
            )
        con.commit()

    # Import existing Google Search Console CSVs if present
    gsc_imported = 0
    if GSC_EXPORT_DIR.exists():
        for csv_name in ("Queries.csv", "Pages.csv"):
            p = GSC_EXPORT_DIR / csv_name
            if p.exists():
                gsc_imported += import_gsc_csv(cfg, p, snapshot_date="2026-07-14")

    append_handoff(cfg, f"Initialized SPG Growth tenant inside Multi-Business Platform (seeded SEO, CRO, Content, Social + imported {gsc_imported} GSC rows).")
    print(f"SPG SEED COMPLETE | DB: {cfg.db_path} | GSC rows imported: {gsc_imported}")


if __name__ == "__main__":
    seed()
