"""
Idempotently seeds Golden Leopard's CRO experiments, Content Pipeline, and Social Calendar
(4 YouTube Shorts + 14-Day Branded LinkedIn Campaign) into golden_leopard.db.
"""
from __future__ import annotations

import datetime
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.db import SCHEMA_SQL


def seed_db(db_path: Path) -> dict[str, int]:
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA_SQL)

    # 1. CRO Experiments (3)
    cro_rows = [
        (
            "WhatsApp + COA Quick-Request Sticky Bar",
            "https://www.goldenleopard.fr/products",
            "Lead Capture",
            "Distributors evaluating water-soluble NPK & EDDHA-Fe 6% convert 2x faster when they can request TDS/COA directly on WhatsApp.",
            "Add sticky 'Request COA / FOB Quote on WhatsApp (+44 7460 184040)' bar on all product spec pages.",
            "RFQ / WhatsApp Click Rate (%)",
            "Planned",
            "Zero OEM names; qualify destination port & volume first.",
        ),
        (
            "FOB/CIF Container Quote Form with Destination Port",
            "https://www.goldenleopard.fr/contact",
            "Booking/RFP",
            "Pre-qualifying destination port, product grade, and 20'GP/40'HC volume reduces back-and-forth by 50%.",
            "Replace generic contact form with structured B2B Export RFQ (Destination Port, Product Group, Tonnage, Incoterm).",
            "Qualified RFQ Completion Rate (%)",
            "Planned",
            "Auto-exclude Europe/Israel from outbound routing.",
        ),
        (
            "Regional Crop Program Hero (MENA, Africa & Central Asia)",
            "https://www.goldenleopard.fr/",
            "Hero/Hook",
            "Highlighting chloride-free fertigation & calcareous soil solutions immediately signals B2B export specialization.",
            "Test technical value proposition hero with direct downloadable 2026/2027 B2B Product Catalogue CTA.",
            "Catalogue Download Rate (%)",
            "Planned",
            "Track clicks via GA4 event.",
        ),
    ]
    cro_added = 0
    for name, url, stage, hyp, chg, metric, status, notes in cro_rows:
        exists = con.execute("SELECT 1 FROM cro_experiments WHERE name=?", (name,)).fetchone()
        if not exists:
            con.execute(
                "INSERT INTO cro_experiments (name, page_url, funnel_stage, hypothesis, change_summary, primary_metric, status, notes, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (name, url, stage, hyp, chg, metric, status, notes, now),
            )
            cro_added += 1

    # 2. Content Pipeline (6)
    content_rows = [
        ("14-Day Branded LinkedIn Agronomy Campaign (Dec 19 - Jan 1)", "Campaign Pack", "water soluble NPK distributor", "MENA, Africa & Central Asia Importers", "https://www.goldenleopard.fr/products", "Commercial", "WhatsApp / Email RFQ", "Drafted", "2026-12-19", "campaign-2026-12-linkedin-2weeks/LINKEDIN_14_POSTS_COPY.md"),
        ("YouTube Shorts Sprint 2 — 4K Kling 3.0 Multilingual Reels (AR/FR/RU)", "Video Series", "specialty fertilizer exporter", "Regional Agro-Distributors", "https://www.youtube.com/@GoldenLeopard", "Commercial", "Subscribe + RFQ", "Published", "2026-12-16", "campaign-2026-12-sprint2/videos/"),
        ("Chloride-Free Water-Soluble NPK for GCC & Iraq Protected Agriculture", "Technical Article", "chloride free NPK fertigation", "Greenhouse & Drip-Irrigation Importers", "https://www.goldenleopard.fr/products", "Technical-Evaluation", "Request TDS & COA", "Briefed", "2026-12-22", ""),
        ("EDDHA-Fe 6% (4.8% ortho-ortho) vs EDTA in High-pH Calcareous Soils", "Technical Article", "EDDHA Fe 6 ortho ortho", "Citrus & Olive Agronomy Buyers", "https://www.goldenleopard.fr/products", "Technical-Evaluation", "Request Sample / Quote", "Briefed", "2026-12-26", ""),
        ("Calcium Nitrate + MgSO4 Tank-A / Tank-B Fertigation Compatibility Guide", "Demo Guide", "calcium nitrate magnesium sulfate tank mix", "North Africa Greenhouse Growers & Importers", "https://www.goldenleopard.fr/products", "Informational", "Download Programme PDF", "Idea", "2026-12-29", ""),
        ("Q1 2027 Specialty Fertilizer Container Consolidation & Export Guide", "Whitepaper", "specialty fertilizer FOB CIF container", "B2B Agro-Trading Companies", "https://www.goldenleopard.fr/contact", "Commercial", "Book Q1 Container Slot", "Idea", "2027-01-02", ""),
    ]
    content_added = 0
    for row in content_rows:
        exists = con.execute("SELECT 1 FROM content_pipeline WHERE title=?", (row[0],)).fetchone()
        if not exists:
            con.execute(
                "INSERT INTO content_pipeline (title, content_type, target_keyword, target_audience, target_url, search_intent, cta_goal, status, scheduled_date, file_path, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (*row, now),
            )
            content_added += 1

    # 3. Social Posts (4 YouTube Shorts + 14 LinkedIn Branded Cards)
    social_rows = [
        ("YouTube", "Short/Reel", "AR", "Chloride-Free Water-Soluble NPK for GCC & Iraq Greenhouses", "YouTube ID: Xg6vxvAk4Eg (1,003 views in 2 days)", "GL_Story_AR_ChlorideFree_WSF_GCC_Iraq_9x16.mp4", "2026-12-16 10:00", "Published", 1003),
        ("YouTube", "Short/Reel", "FR", "Calcium Nitrate & MgSO4 for Tunisia & Morocco Fertigation", "Scheduled on YouTube Studio (YouTube-First rule)", "GL_Story_FR_CalciumNitrate_MgSO4_Tunisia_Morocco_9x16.mp4", "2026-12-19 10:00", "Scheduled", 0),
        ("YouTube", "Short/Reel", "RU", "Seaweed Extract & Amino Acid 80% for Central Asia Orchards", "Scheduled on YouTube Studio (YouTube-First rule)", "GL_Story_RU_Seaweed_Amino80_CentralAsia_9x16.mp4", "2026-12-23 10:00", "Scheduled", 0),
        ("YouTube", "Short/Reel", "AR", "EDDHA-Fe 6% (4.8% o-o) for Calcareous Soils", "Scheduled on YouTube Studio (YouTube-First rule)", "GL_Story_AR_EDDHA_Fe6_CalcareousSoil_9x16.mp4", "2026-12-27 10:00", "Scheduled", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 01 — Precision Fertigation in Protected Tomatoes", "Zero-text Nano Banana visual + official logo", "cards_jpg/day01.jpg", "2026-12-19 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 02 — 100% Chloride-Free Solubility Lab Verification", "Zero-text Nano Banana visual + official logo", "cards_jpg/day02.jpg", "2026-12-20 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 03 — Solving Iron Chlorosis in Calcareous Citrus Groves", "Zero-text Nano Banana visual + official logo", "cards_jpg/day03.jpg", "2026-12-21 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 04 — Spring Biostimulant Recovery for Central Asian Orchards", "Zero-text Nano Banana visual + official logo", "cards_jpg/day04.jpg", "2026-12-22 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 05 — MKP 0-52-34 for Root Establishment & Flowering", "Zero-text Nano Banana visual + official logo", "cards_jpg/day05.jpg", "2026-12-23 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 06 — Potassium Fulvate Stability in Hard Irrigation Water", "Zero-text Nano Banana visual + official logo", "cards_jpg/day06.jpg", "2026-12-24 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 07 — High-K Finishing for Brix, Color & Export Shelf Life", "Zero-text Nano Banana visual + official logo", "cards_jpg/day07.jpg", "2026-12-25 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 08 — Chelated EDTA Micronutrients (Zn, Mn, Cu, Fe)", "Zero-text Nano Banana visual + official logo", "cards_jpg/day08.jpg", "2026-12-26 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 09 — Export-Ready Palletization & Mixed Container Consolidation", "Zero-text Nano Banana visual + official logo", "cards_jpg/day09.jpg", "2026-12-27 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 10 — Balanced 20-20-20 + TE Vegetative Vigor", "GPT-Image-2 visual + official logo", "cards_jpg/day10.jpg", "2026-12-28 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 11 — Calcareous Olive & Fruit Tree Nutrition", "GPT-Image-2 visual + official logo", "cards_jpg/day11.jpg", "2026-12-29 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 12 — Humic Acid 70% Soil Structure & CEC Restoration", "GPT-Image-2 visual + official logo", "cards_jpg/day12.jpg", "2026-12-30 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 13 — Q1 2027 Container Planning & Maritime Lead Times", "GPT-Image-2 visual + official logo", "cards_jpg/day13.jpg", "2026-12-31 09:00", "Ready", 0),
        ("LinkedIn", "Technical Post", "EN", "Day 14 — 2027 Specialty Fertilizer Outlook for Distributors", "GPT-Image-2 visual + official logo", "cards_jpg/day14.jpg", "2027-01-01 09:00", "Ready", 0),
    ]
    social_added = 0
    for plat, fmt, lang, title, copy, asset, sched, status, imp in social_rows:
        exists = con.execute("SELECT 1 FROM social_posts WHERE title=?", (title,)).fetchone()
        if not exists:
            con.execute(
                "INSERT INTO social_posts (platform, format, language, title, copy, asset_path, scheduled_at, status, impressions, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (plat, fmt, lang, title, copy, asset, sched, status, imp, now),
            )
            social_added += 1

    con.commit()
    con.close()
    return {"cro_added": cro_added, "content_added": content_added, "social_added": social_added}


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "businesses" / "golden_leopard" / "data" / "golden_leopard.db"
    res = seed_db(target)
    print(f"Seeded {target}: {res}")
