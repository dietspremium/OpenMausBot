#!/usr/bin/env python3
"""Campaign Brainstorming Context & Draft-Only Post Storage for OpenMausBot.

HARD SAFETY LOCK: PUBLISH_ENABLED = False.
This module NEVER publishes to Facebook, Pinterest, Instagram, LinkedIn, or any
external network. Every campaign and post is saved strictly as a local draft for
MiroFish cohort audit and manual user review.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PUBLISH_ENABLED = False  # Hard-locked during implementation & testing phase

OPENMAUSBOT_ROOT = Path(os.environ.get("OPENMAUSBOT_ROOT", "/var/www/html/OpenMausBot"))
DRAFTS_DIR = OPENMAUSBOT_ROOT / ".runtime" / "campaign-drafts"
SOCIAL_SKILL_DIR = Path(
    os.environ.get(
        "DIETSPREMIUM_ROOT",
        "/home/code33/Projects/dietspremium/html",
    )
) / ".agents" / "skills" / "dietspremium-social-media-generator"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64] or "campaign"


def get_campaign_catalog_context() -> dict[str, Any]:
    return {
        "publish_enabled": PUBLISH_ENABLED,
        "publish_policy": "DRAFT_ONLY — zero external publishing permitted. All outputs saved locally for MiroFish audit and human approval.",
        "brand_identity": {
            "palette": {
                "canvas_primary": "#FFFFFF (Pure White)",
                "canvas_warm": "#F5F5F4 (Soft Warm Stone)",
                "mint_tint": "#E8FBF7 (Soft Mint Tint)",
                "accent": "#1AD5B0 (Clinical Mint — ALWAYS paired with #141414 dark text)",
                "ink": "#141414 / #222222 (Charcoal Black)",
                "borders": "#E4E6EB",
            },
            "banned_colors": ["purple/violet", "corporate orange/amber on cards", "pitch-black #111111 canvas"],
            "copywriting_rules": [
                "Naturalna, ciepła, ludzka polszczyzna (zero AI slopu, zero anglicyzmów typu 'w App', zero 'Indeks IG')",
                "Pełne nazwy makro: Białko, Tłuszcze, Węglowodany, Błonnik, Indeks glikemiczny (IG)",
                "Miary domowe w przepisach (łyżka, sztuka, garść, kromka — bez wagi kuchennej)",
                "Subskrypcje: zawsze '0 zł Okres próbny' i 'Wypróbuj za darmo'",
                "Obowiązkowa weryfikacja w MiroFish Offline >= 90% w języku polskim przed tłumaczeniem na DE/EN",
            ],
        },
        "target_channels": {
            "facebook_pages": ["fb_pl (DietsPremium PL)", "fb_de (DietsPremium DE)", "fb_usa (DietsPremium EN)", "fb_pl_pnp (Programista na Pompie — IT Track)"],
            "pinterest_boards": ["pinterest_pl", "pinterest_de", "pinterest_usa", "pinterest_pl_pnp (Programista na Pompie)"],
            "inactive_channels": ["X / Twitter (wyłączone z publikacji)"],
        },
        "available_card_layouts_60": {
            "recipe": "V1..V20 (Marketing Hero, Household Measures, Nutri-Score + ABO Blood Type, Hybrid)",
            "diet_template": "V1..V10 (Daily macros, clinical goal pills, conversion value bullets)",
            "article": "V1..V10 (3 clinical takeaways + KLUCZOWY WNIOSEK KLINICZNY)",
            "subscription_b2c_b2b": "V1..V10 (Konto PRO, Trener Professional, Studio Professional — 0 zł Okres próbny + AI Claude/ChatGPT/Gemini)",
            "thematic": "V1..V10 + dedykowany tor IT 'Programista na Pompie' (pl_pnp)",
            "reference_templates_dir": str(SOCIAL_SKILL_DIR / "resources" / "accepted-templates"),
        },
        "offer_pillars_for_brainstorming": [
            {"tier": "Free", "hook": "Darmowe kalkulatory (BMI, CPM/PPM, nawodnienie, BBT), wyszukiwarka AI + szukanie obrazem, baza przepisów i alergenów"},
            {"tier": "B2C PRO", "hook": "Generator diet 14–31 dni z miarami domowymi i listą zakupów PDF + plany treningowe + Stack Auditor + dostęp MCP dla Claude/ChatGPT/Gemini (0 zł okres próbny)"},
            {"tier": "Trener / Specjalista B2B", "hook": "Panel podopiecznych, indywidualne diety i treningi z PDF z logo poradni, kalendarz zapisów, wizytówka na mapie"},
            {"tier": "Studio B2B", "hook": "Wspólny panel dla całego zespołu dietetyków/trenerów/fizjoterapeutów"},
            {"tier": "E-booki & Sklep", "hook": "E-booki kliniczne (np. Lekki Brzuch) + sklep fitness/wellness (/sklep) z 13 kampaniami sezonowymi"},
        ],
        "drafts_dir": str(DRAFTS_DIR),
    }


def save_campaign_draft(
    campaign_name: str,
    objective: str,
    target_cohorts: list[str],
    posts: list[dict[str, Any]],
    notes: str = "",
) -> dict[str, Any]:
    DRAFTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    slug = f"{stamp}_{_slugify(campaign_name)}"
    folder = DRAFTS_DIR / slug
    folder.mkdir(parents=True, exist_ok=True)

    payload = {
        "campaign_name": campaign_name,
        "slug": slug,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": "draft_only",
        "published": False,
        "publish_guard": "HARD_DISABLED_UNTIL_APPROVED",
        "objective": objective,
        "target_cohorts": target_cohorts,
        "notes": notes,
        "posts": posts,
    }
    json_path = folder / "campaign.json"
    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md_lines = [
        f"# Szkic kampanii (DRAFT ONLY): {campaign_name}",
        "",
        f"- **Status**: `DRAFT ONLY` (publikacja zablokowana — wymaga ręcznej akceptacji i audytu MiroFish >= 90%)",
        f"- **Cel**: {objective}",
        f"- **Kohorty docelowe**: {', '.join(target_cohorts) if target_cohorts else 'ogólne B2C/B2B'}",
        "",
    ]
    if notes:
        md_lines.extend(["## Notatki strategiczne", "", notes, ""])
    for idx, post in enumerate(posts, 1):
        md_lines.extend([
            f"## Post #{idx}: {post.get('title', 'Bez tytułu')}",
            f"- **Platforma / Kanał**: {post.get('platform', 'facebook / pinterest')}",
            f"- **Sugerowany layout 1080×1080**: {post.get('layout_variant', 'thematic V1 / recipe V1')}",
            f"- **CTA**: {post.get('cta', 'Wypróbuj za darmo')}",
            "",
            str(post.get("copy", "")),
            "",
        ])
    md_path = folder / "campaign.md"
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    return {
        "saved": True,
        "published": False,
        "publish_guard": "HARD_DISABLED_UNTIL_APPROVED",
        "slug": slug,
        "draft_json": str(json_path),
        "draft_markdown": str(md_path),
        "posts_count": len(posts),
    }


def list_campaign_drafts(limit: int = 20) -> dict[str, Any]:
    if not DRAFTS_DIR.is_dir():
        return {"drafts_dir": str(DRAFTS_DIR), "publish_enabled": PUBLISH_ENABLED, "drafts": []}
    drafts = []
    for folder in sorted(DRAFTS_DIR.iterdir(), reverse=True)[:limit]:
        jp = folder / "campaign.json"
        if not jp.is_file():
            continue
        try:
            data = json.loads(jp.read_text(encoding="utf-8"))
            drafts.append({
                "slug": folder.name,
                "campaign_name": data.get("campaign_name"),
                "created_utc": data.get("created_utc"),
                "status": data.get("status", "draft_only"),
                "posts_count": len(data.get("posts", [])),
                "path": str(jp),
            })
        except Exception:
            continue
    return {
        "drafts_dir": str(DRAFTS_DIR),
        "publish_enabled": PUBLISH_ENABLED,
        "drafts": drafts,
    }
