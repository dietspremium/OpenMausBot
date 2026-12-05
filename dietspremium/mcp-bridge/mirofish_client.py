#!/usr/bin/env python3
"""MiroFish Offline 13-Cohort & Multimodal Photo Rating Client for OpenMausBot.

Reuses the canonical cohort registry in /var/www/html/mirofish-offline without
duplicating personas. Routes cohort scoring to the local/LAN llama.cpp GPU node
(default http://192.168.1.243:18082/v1) while combining deterministic Pillow
pixel forensics + Vision LLM inspection for photo ratings.
"""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import os
import re
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from PIL import Image, ImageFilter, ImageStat

MIROFISH_DIR = Path(os.environ.get("MIROFISH_DIR", "/var/www/html/mirofish-offline"))
DIETSPREMIUM_ROOT = Path(os.environ.get("DIETSPREMIUM_ROOT", "/home/code33/Projects/dietspremium/html"))
DEFAULT_LLM_BASE = os.environ.get("MIROFISH_LLM_BASE", "http://192.168.1.243:18082/v1").rstrip("/")

COHORT_PRESETS: dict[str, list[int]] = {
    "quick4": [1, 2, 7, 10],
    "marketing": [1, 2, 3, 4, 5, 7, 8, 10],
    "core10": list(range(1, 11)),
    "all12": list(range(1, 13)),
    "all13": list(range(1, 14)),
}

STOCK_WATERMARK_KEYWORDS = (
    "shutterstock",
    "getty",
    "istock",
    "adobe stock",
    "alamy",
    "123rf",
    "depositphotos",
    "dreamstime",
    "stockphoto",
)


def _load_env_secrets() -> dict[str, str]:
    """Read optional API keys lazily from project .env.local without persisting them."""
    cfg: dict[str, str] = {}
    for env_path in (DIETSPREMIUM_ROOT / ".env.local", MIROFISH_DIR / ".env"):
        if not env_path.is_file():
            continue
        try:
            for raw in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                val = v.strip().strip('"').strip("'")
                if val and k.strip() not in cfg:
                    cfg[k.strip()] = val
        except OSError:
            continue
    return cfg


def load_canonical_cohorts() -> list[dict[str, Any]]:
    cohorts_file = MIROFISH_DIR / "backend" / "app" / "services" / "dietspremium_swarm_cohorts.py"
    if not cohorts_file.is_file():
        raise FileNotFoundError(f"Canonical cohorts file not found: {cohorts_file}")
    spec = importlib.util.spec_from_file_location("dp_swarm_cohorts", cohorts_file)
    if not spec or not spec.loader:
        raise RuntimeError(f"Failed to load spec from {cohorts_file}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cohorts = getattr(mod, "CANONICAL_10_COHORTS", [])
    return list(cohorts)


def resolve_selected_cohorts(
    preset: str = "marketing",
    cohort_numbers: list[int] | None = None,
) -> list[dict[str, Any]]:
    all_cohorts = load_canonical_cohorts()
    if cohort_numbers:
        wanted = {int(n) for n in cohort_numbers if 1 <= int(n) <= len(all_cohorts)}
        selected = [all_cohorts[i - 1] for i in sorted(wanted)]
        if selected:
            return selected
    indices = COHORT_PRESETS.get(preset.lower(), COHORT_PRESETS["marketing"])
    return [all_cohorts[i - 1] for i in indices if 1 <= i <= len(all_cohorts)]


def _http_json(
    url: str,
    payload: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 120,
) -> dict[str, Any]:
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers=req_headers,
        method="POST" if payload is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def detect_best_local_model(preferred: str = "", require_vision: bool = False) -> tuple[str, bool]:
    """Pick an already-loaded model on llama-server to avoid VRAM thrashing."""
    try:
        listing = _http_json(f"{DEFAULT_LLM_BASE}/models", timeout=5)
    except Exception:
        fallback = preferred or "Qwen3.5-9B-Q4_K_M"
        return fallback, False

    models = listing.get("data", [])
    if require_vision:
        for m in models:
            mods = m.get("architecture", {}).get("input_modalities", [])
            args = " ".join(m.get("status", {}).get("args", []))
            if "image" in mods or "mmproj" in args:
                return m["id"], True
        return "", False

    ids = [m["id"] for m in models]
    if preferred and preferred in ids:
        return preferred, False

    # Prefer already-loaded high-quality model (avoid --models-max 1 reload cost)
    good_order = [
        "Qwen3.5-9B-Q4_K_M",
        "Qwen3-8B-Q4_K_M",
        "gemma-4-E4B-it-Q4_K_M",
        "Bielik-11B-v2.3-Instruct.Q4_K_M",
    ]
    for m in models:
        if m.get("status", {}).get("value") == "loaded" and m["id"] in good_order:
            return m["id"], False
    for cand in good_order:
        if cand in ids:
            return cand, False
    return (ids[0] if ids else "Qwen3.5-9B-Q4_K_M"), False


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def _call_local_llm_json(
    system_prompt: str,
    user_prompt: str,
    model_id: str,
    max_tokens: int = 700,
    temperature: float = 0.15,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model_id,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if any(tag in model_id.lower() for tag in ("qwen3", "gemma-4", "gemma4")):
        payload["chat_template_kwargs"] = {"enable_thinking": False}

    resp = _http_json(f"{DEFAULT_LLM_BASE}/chat/completions", payload=payload, timeout=180)
    content = resp["choices"][0]["message"]["content"]
    parsed = _extract_json_object(content)
    parsed["_model_used"] = model_id
    return parsed


def list_cohorts_and_verdicts() -> dict[str, Any]:
    cohorts = load_canonical_cohorts()
    verdicts = sorted(
        p.name for p in MIROFISH_DIR.glob("mirofish_*verdict*.json")
    )
    scripts = sorted(
        p.name
        for p in (MIROFISH_DIR / "backend" / "scripts").glob("run_*.py")
    )
    loaded_model, _ = detect_best_local_model()
    return {
        "mirofish_dir": str(MIROFISH_DIR),
        "gpu_endpoint": DEFAULT_LLM_BASE,
        "active_local_model": loaded_model,
        "presets": COHORT_PRESETS,
        "cohorts": [
            {
                "number": idx,
                "id": c["id"],
                "name": c["name"],
                "personas": len(c.get("members", [])),
                "share_pct": c.get("share_pct", 0),
                "focus": c.get("focus", ""),
            }
            for idx, c in enumerate(cohorts, 1)
        ],
        "recent_verdicts_count": len(verdicts),
        "recent_verdicts": verdicts[-25:],
        "available_scripts_count": len(scripts),
    }


def read_verdict_file(filename: str, max_chars: int = 12000) -> dict[str, Any]:
    safe_name = Path(filename).name
    target = MIROFISH_DIR / safe_name
    if not target.is_file() or not safe_name.endswith(".json"):
        raise FileNotFoundError(f"Verdict JSON not found in {MIROFISH_DIR}: {safe_name}")
    raw = target.read_text(encoding="utf-8", errors="replace")
    if len(raw) <= max_chars:
        try:
            return {"filename": safe_name, "data": json.loads(raw)}
        except json.JSONDecodeError:
            return {"filename": safe_name, "raw": raw}
    return {
        "filename": safe_name,
        "truncated": True,
        "total_chars": len(raw),
        "preview": raw[:max_chars],
    }


def audit_text_with_cohorts(
    content: str,
    context_type: str = "campaign_post",
    goal: str = "Ocena ciepła komunikacji, zaufania klinicznego, braku AI slopu oraz potencjału konwersji w DietsPremium.",
    preset: str = "marketing",
    cohort_numbers: list[int] | None = None,
    preferred_model: str = "",
) -> dict[str, Any]:
    cohorts = resolve_selected_cohorts(preset=preset, cohort_numbers=cohort_numbers)
    model_id, _ = detect_best_local_model(preferred=preferred_model)

    system_prompt = (
        "Jesteś niezależnym, wymagającym panelem audytorów MiroFish Offline dla platformy DietsPremium (Nutrition OS). "
        "Oceniasz propozycję z perspektywy przypisanej kohorty odbiorców — uczciwie, bez lukrowania i bez AI slopu. "
        "Zwracaj WYŁĄCZNIE poprawny obiekt JSON w języku polskim o polach:\n"
        "{\n"
        '  "score_pct": 0,\n'
        '  "approved": true,\n'
        '  "warmth_trust_score": 0,\n'
        '  "conversion_appeal_score": 0,\n'
        '  "clinical_legal_safety_score": 0,\n'
        '  "spokesperson": "Imię Nazwisko (rola z kohorty)",\n'
        '  "strengths_pl": ["konkretny plus 1", "konkretny plus 2"],\n'
        '  "flaws_pl": ["konkretna wada lub ryzyko 1"],\n'
        '  "actionable_fixes_pl": ["konkretna poprawka 1"],\n'
        '  "verdict_pl": "2-3 konkretne zdania oceny z perspektywy kohorty"\n'
        "}\n"
        "Skala wszystkich ocen: 0–100. Próg approved: score_pct >= 90 i brak krytycznych wad prawnych/klinicznych."
    )

    def eval_one(cohort: dict[str, Any]) -> dict[str, Any]:
        members = "; ".join(
            f"{m[1]} ({m[2]}l, {m[5]})" for m in cohort.get("members", [])[:5]
        )
        user_prompt = (
            f"TYP MATERIAŁU: {context_type}\n"
            f"CEL AUDYTU: {goal}\n\n"
            f"KOHORTA: {cohort['name']} (person: {len(cohort.get('members', []))})\n"
            f"FOKUS KOHORTY: {cohort.get('focus', '')}\n"
            f"REPREZENTANCI: {members}\n\n"
            f"TREŚĆ DO OCENY:\n---\n{content[:6000]}\n---"
        )
        res = _call_local_llm_json(system_prompt, user_prompt, model_id=model_id)
        score = float(res.get("score_pct", 0))
        return {
            "cohort_id": cohort["id"],
            "cohort_name": cohort["name"],
            "score_pct": round(score, 1),
            "approved": bool(res.get("approved", score >= 90)),
            "warmth_trust_score": res.get("warmth_trust_score"),
            "conversion_appeal_score": res.get("conversion_appeal_score"),
            "clinical_legal_safety_score": res.get("clinical_legal_safety_score"),
            "spokesperson": res.get("spokesperson", ""),
            "strengths_pl": res.get("strengths_pl", []),
            "flaws_pl": res.get("flaws_pl", []),
            "actionable_fixes_pl": res.get("actionable_fixes_pl", []),
            "verdict_pl": res.get("verdict_pl", ""),
        }

    # llama-server runs with -np 1, so max_workers=2 pipelines network/JSON cleanly without timeouts
    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(eval_one, c) for c in cohorts]
        for fut in as_completed(futures):
            results.append(fut.result())

    order_map = {c["id"]: idx for idx, c in enumerate(cohorts)}
    results.sort(key=lambda r: order_map.get(r["cohort_id"], 999))

    avg_score = round(
        sum(r["score_pct"] for r in results) / max(1, len(results)), 2
    )
    approved_count = sum(1 for r in results if r["approved"])
    return {
        "mode": "mirofish_text_audit",
        "context_type": context_type,
        "model_used": model_id,
        "gpu_endpoint": DEFAULT_LLM_BASE,
        "cohorts_evaluated": len(results),
        "cohorts_approved": approved_count,
        "overall_score_pct": avg_score,
        "verdict": "PASS" if avg_score >= 90.0 and approved_count == len(results) else "NEEDS_REVISION",
        "results": results,
    }


def _relative_luminance(r: float, g: float, b: float) -> float:
    def ch(v: float) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast_ratio(l1: float, l2: float) -> float:
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def inspect_image_forensics(image_path: Path) -> tuple[dict[str, Any], str]:
    """Layer 1: Deterministic Pillow pixel, WCAG contrast, sharpness & EXIF/IPTC forensics."""
    if not image_path.is_file():
        raise FileNotFoundError(f"Image file not found: {image_path}")

    size_bytes = image_path.stat().st_size
    with Image.open(image_path) as im:
        fmt = im.format or image_path.suffix.lstrip(".").upper()
        width, height = im.size
        exif_flags: list[str] = []
        raw_info = " ".join(f"{k}:{v}" for k, v in (im.info or {}).items()).lower()
        try:
            exif = im.getexif()
            if exif:
                raw_info += " " + " ".join(str(v) for v in exif.values()).lower()
        except Exception:
            pass
        for kw in STOCK_WATERMARK_KEYWORDS:
            if kw in raw_info:
                exif_flags.append(f"Suspicious stock metadata keyword: {kw}")

        rgb = im.convert("RGB")
        stat = ImageStat.Stat(rgb)
        mean_r, mean_g, mean_b = stat.mean
        std_r, std_g, std_b = stat.stddev
        lum = _relative_luminance(mean_r, mean_g, mean_b)
        contrast_dark = round(_contrast_ratio(lum, _relative_luminance(20, 20, 20)), 2)
        contrast_white = round(_contrast_ratio(lum, 1.0), 2)

        # Edge-based sharpness proxy
        edges = rgb.convert("L").filter(ImageFilter.FIND_EDGES)
        sharpness = round(ImageStat.Stat(edges).stddev[0], 2)

        # Quantized dominant colors (top 4 hex) + Clinical Mint (#1AD5B0) pixel coverage
        small = rgb.resize((96, 96), Image.Resampling.BILINEAR)
        mint_hits = 0
        total_px = 96 * 96
        pixels = small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata()
        for r_px, g_px, b_px in pixels:
            if abs(r_px - 26) <= 55 and abs(g_px - 213) <= 55 and abs(b_px - 176) <= 55:
                mint_hits += 1
        mint_coverage_pct = round((mint_hits / total_px) * 100.0, 2)

        quant = small.quantize(colors=4, method=Image.Quantize.MEDIANCUT)
        palette = quant.getpalette() or []
        counts = sorted(quant.getcolors() or [], reverse=True)[:4]
        dominant_hex = []
        for _, idx in counts:
            r, g, b = palette[idx * 3 : idx * 3 + 3]
            dominant_hex.append(f"#{r:02X}{g:02X}{b:02X}")

        # Encode resized JPEG data URL for Vision LLM
        preview = rgb.copy()
        preview.thumbnail((1280, 1280), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        preview.save(buf, format="JPEG", quality=86, optimize=True)
        data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    aspect = round(width / max(1, height), 3)
    forensics = {
        "file": str(image_path),
        "format": fmt,
        "width": width,
        "height": height,
        "aspect_ratio": aspect,
        "size_kb": round(size_bytes / 1024.0, 1),
        "mean_rgb": [round(mean_r), round(mean_g), round(mean_b)],
        "color_variance": round((std_r + std_g + std_b) / 3.0, 1),
        "relative_luminance": round(lum, 3),
        "wcag_contrast_dark_text_#141414": contrast_dark,
        "wcag_contrast_white_text_#FFFFFF": contrast_white,
        "sharpness_score": sharpness,
        "dominant_colors_hex": dominant_hex,
        "clinical_mint_#1AD5B0_accent_coverage_pct": mint_coverage_pct,
        "copyright_metadata_warnings": exif_flags,
    }
    return forensics, data_url


def _extract_vision_observation(
    data_url: str,
    context_type: str,
    forensics: dict[str, Any],
) -> tuple[str, str]:
    """Layer 2: True pixel inspection via local mmproj -> Mistral Pixtral -> Gemini Vision -> OpenAI Vision."""
    prompt = (
        f"Przeanalizuj dokładnie to zdjęcie przeznaczone dla platformy DietsPremium (typ: {context_type}). "
        "Opisz obiektywnie i krytycznie (po polsku, 8-12 punktów): "
        "1) Co dokładnie jest na kadrze (ludzie, jedzenie, sprzęt, tło, napisy, badge, rekwizyty), "
        "2) Jakość fotograficzna, światło, ostrość, naturalność (czy widać artefakty AI, nienaturalne dłonie/twarze/napisy?), "
        "3) Kompozycja, przycięcia, czytelność stref pod tekst / wyszukiwarkę / CTA, "
        "4) Zgodność z jasną, ciepłą estetyką kliniczno-lifestylową DietsPremium (#FFFFFF, #F5F5F4, #1AD5B0 Clinical Mint, #141414), "
        "5) Czy są widoczne znaki wodne, cudze logotypy lub błędy językowe w napisach na obrazie."
    )

    # 2a. Try local vision-capable model if mmproj is enabled on GPU node
    local_vision_model, has_local_vision = detect_best_local_model(require_vision=True)
    if has_local_vision and local_vision_model:
        try:
            payload = {
                "model": local_vision_model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    }
                ],
                "temperature": 0.15,
                "max_tokens": 900,
                "chat_template_kwargs": {"enable_thinking": False},
            }
            resp = _http_json(f"{DEFAULT_LLM_BASE}/chat/completions", payload=payload, timeout=120)
            text = resp["choices"][0]["message"]["content"]
            return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip(), f"local:{local_vision_model}"
        except Exception:
            pass

    env_cfg = _load_env_secrets()
    cloud_candidates: list[tuple[str, str, str, str]] = []

    mistral_key = os.environ.get("MISTRAL_API_KEY") or env_cfg.get("MISTRAL_API_KEY") or env_cfg.get("_MISTRAL_API_KEY", "")
    if mistral_key:
        cloud_candidates.append((
            "https://api.mistral.ai/v1/chat/completions",
            "pixtral-12b-2409",
            mistral_key,
            "mistral-vision:pixtral-12b-2409",
        ))

    for g_var in ("GEMINI_API_KEY", "API_GEMINI_KEY"):
        g_key = os.environ.get(g_var) or env_cfg.get(g_var, "")
        if g_key:
            cloud_candidates.append((
                "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
                "gemini-2.5-flash",
                g_key,
                "gemini-vision:gemini-2.5-flash",
            ))

    openai_key = os.environ.get("OPENAI_API_KEY") or env_cfg.get("OPENAI_API_KEY", "")
    if openai_key:
        cloud_candidates.append((
            "https://api.openai.com/v1/chat/completions",
            "gpt-4o-mini",
            openai_key,
            "openai-vision:gpt-4o-mini",
        ))

    for url, mdl, key, label in cloud_candidates:
        try:
            payload = {
                "model": mdl,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": data_url}},
                        ],
                    }
                ],
                "temperature": 0.15,
                "max_tokens": 900,
            }
            resp = _http_json(
                url,
                payload=payload,
                headers={"Authorization": f"Bearer {key}"},
                timeout=90,
            )
            return resp["choices"][0]["message"]["content"].strip(), label
        except Exception:
            continue

    return (
        "Brak aktywnego ekstraktora Vision API (lokalny węzeł 192.168.1.243 nie ma obecnie mmproj, a klucze Vision nie odpowiedziały). "
        f"Ocena bazuje na telemetrii pikseli Pillow ({forensics['width']}x{forensics['height']}px, "
        f"dominujące kolory {forensics['dominant_colors_hex']}, Clinical Mint={forensics['clinical_mint_#1AD5B0_accent_coverage_pct']}%, "
        f"kontrast ciemny={forensics['wcag_contrast_dark_text_#141414']}:1) oraz opisie wizualnym przekazanym przez asystenta."
    ), "pillow-telemetry-only"


def rate_photo_with_mirofish(
    image_path: str,
    context_type: str = "social_media_card",
    goal: str = "Ocena estetyki, zaufania, braku AI artefaktów, zgodności z paletą DietsPremium i konwersji.",
    visual_description: str = "",
    preset: str = "marketing",
    cohort_numbers: list[int] | None = None,
    preferred_model: str = "",
) -> dict[str, Any]:
    path = Path(image_path).expanduser().resolve()
    forensics, data_url = inspect_image_forensics(path)
    vision_obs, vision_source = _extract_vision_observation(data_url, context_type, forensics)

    cohorts = resolve_selected_cohorts(preset=preset, cohort_numbers=cohort_numbers)
    model_id, _ = detect_best_local_model(preferred=preferred_model)

    system_prompt = (
        "Jesteś krytycznym panelem wizyjnym MiroFish Offline dla platformy DietsPremium. "
        "Oceniasz zdjęcie/grafikę na podstawie telemetrii pikseli oraz szczegółowej obserwacji wizyjnej. "
        "Nie zawyżaj ocen. Wyłapuj artefakty AI, nienaturalne kadry, słaby kontrast WCAG AAA, "
        "brak spójności z marką (Clinical Mint #1AD5B0, Pure White #FFFFFF, Warm Stone #F5F5F4, Charcoal #141414) "
        "oraz ryzyka prawne/wizerunkowe. Zwróć WYŁĄCZNIE JSON:\n"
        "{\n"
        '  "score_pct": 0,\n'
        '  "approved": true,\n'
        '  "visual_appeal_score": 0,\n'
        '  "brand_fit_score": 0,\n'
        '  "trust_authenticity_score": 0,\n'
        '  "wcag_legibility_score": 0,\n'
        '  "spokesperson": "Imię Nazwisko (rola)",\n'
        '  "what_works_pl": ["plus 1"],\n'
        '  "critical_flaws_pl": ["wada 1"],\n'
        '  "recommended_changes_pl": ["konkretna zmiana do promptu/kadru 1"],\n'
        '  "verdict_pl": "2-3 konkretne zdania oceny"\n'
        "}"
    )

    combined_brief = (
        f"TYP GRAFIKI: {context_type}\n"
        f"CEL: {goal}\n\n"
        f"TELEMETRIA PIKSELI (Pillow):\n{json.dumps(forensics, ensure_ascii=False, indent=2)}\n\n"
        f"OBSERWACJA WIZYJNA ({vision_source}):\n{vision_obs}\n"
    )
    if visual_description.strip():
        combined_brief += f"\nDODATKOWY OPIS OD ASYSTENTA/UŻYTKOWNIKA:\n{visual_description.strip()}\n"

    def eval_one(cohort: dict[str, Any]) -> dict[str, Any]:
        members = "; ".join(
            f"{m[1]} ({m[2]}l, {m[5]})" for m in cohort.get("members", [])[:5]
        )
        user_prompt = (
            f"KOHORTA: {cohort['name']} (person: {len(cohort.get('members', []))})\n"
            f"FOKUS KOHORTY: {cohort.get('focus', '')}\n"
            f"REPREZENTANCI: {members}\n\n"
            f"{combined_brief}"
        )
        res = _call_local_llm_json(system_prompt, user_prompt, model_id=model_id)
        score = float(res.get("score_pct", 0))
        return {
            "cohort_id": cohort["id"],
            "cohort_name": cohort["name"],
            "score_pct": round(score, 1),
            "approved": bool(res.get("approved", score >= 90)),
            "visual_appeal_score": res.get("visual_appeal_score"),
            "brand_fit_score": res.get("brand_fit_score"),
            "trust_authenticity_score": res.get("trust_authenticity_score"),
            "wcag_legibility_score": res.get("wcag_legibility_score"),
            "spokesperson": res.get("spokesperson", ""),
            "what_works_pl": res.get("what_works_pl", []),
            "critical_flaws_pl": res.get("critical_flaws_pl", []),
            "recommended_changes_pl": res.get("recommended_changes_pl", []),
            "verdict_pl": res.get("verdict_pl", ""),
        }

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(eval_one, c) for c in cohorts]
        for fut in as_completed(futures):
            results.append(fut.result())

    order_map = {c["id"]: idx for idx, c in enumerate(cohorts)}
    results.sort(key=lambda r: order_map.get(r["cohort_id"], 999))

    avg_score = round(sum(r["score_pct"] for r in results) / max(1, len(results)), 2)
    approved_count = sum(1 for r in results if r["approved"])
    return {
        "mode": "mirofish_photo_rating",
        "context_type": context_type,
        "vision_extractor": vision_source,
        "cohort_model_used": model_id,
        "gpu_endpoint": DEFAULT_LLM_BASE,
        "pixel_forensics": forensics,
        "vision_observation": vision_obs,
        "cohorts_evaluated": len(results),
        "cohorts_approved": approved_count,
        "overall_score_pct": avg_score,
        "verdict": "PASS" if avg_score >= 90.0 and approved_count == len(results) else "NEEDS_REVISION",
        "results": results,
    }
