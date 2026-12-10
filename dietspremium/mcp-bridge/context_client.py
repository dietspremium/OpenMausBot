#!/usr/bin/env python3
"""OpenViking Infinite Memory, Graphify AST & DietsPremium Health Context Client."""

from __future__ import annotations

import json
import os
import shutil
import ssl
import subprocess
import urllib.request
from pathlib import Path
from typing import Any

DIETSPREMIUM_ROOT = Path(os.environ.get("DIETSPREMIUM_ROOT", "/home/code33/Projects/dietspremium/html"))
OPENVIKING_DIR = Path(os.environ.get("OPENVIKING_DIR", "/var/www/html/openviking"))
VIKING_DP_ROOT = OPENVIKING_DIR / "workspace" / "viking" / "user" / "dietspremium" / "memories"
VIKING_RES_ROOT = OPENVIKING_DIR / "workspace" / "viking" / "resources" / "dietspremium"
OV_BIN = shutil.which("ov") or "/usr/local/bin/ov"
GRAPHIFY_BIN = shutil.which("graphify") or "/home/code33/.local/bin/graphify"
GPU_BASE = os.environ.get("MIROFISH_LLM_BASE", "http://192.168.1.243:18082/v1").rstrip("/")


def read_openviking_context(section: str = "overview", name: str = "", max_chars: int = 12000) -> dict[str, Any]:
    """Read L0/L1/L2 memory from OpenViking (gotchas, decisions, tasks, pods, resources)."""
    sec = section.strip().lower()
    if sec == "overview":
        pods = sorted(p.name for p in (VIKING_DP_ROOT / "pods").glob("*.md")) if (VIKING_DP_ROOT / "pods").is_dir() else []
        resources = sorted(p.name for p in VIKING_RES_ROOT.iterdir()) if VIKING_RES_ROOT.is_dir() else []
        gotchas_path = VIKING_DP_ROOT / "gotchas" / "critical_project_gotchas.md"
        handoff_path = VIKING_DP_ROOT / "session_handoff.md"
        decisions_path = VIKING_DP_ROOT / "decisions.md"
        return {
            "openviking_dir": str(OPENVIKING_DIR),
            "pods": pods,
            "resources": resources,
            "session_handoff": handoff_path.read_text(encoding="utf-8", errors="replace")[:4500]
            if handoff_path.is_file()
            else "",
            "recent_decisions": decisions_path.read_text(encoding="utf-8", errors="replace")[-3000:]
            if decisions_path.is_file()
            else "",
            "gotchas_preview": gotchas_path.read_text(encoding="utf-8", errors="replace")[:3500]
            if gotchas_path.is_file()
            else "",
        }

    target: Path | None = None
    if sec == "gotchas":
        target = VIKING_DP_ROOT / "gotchas" / "critical_project_gotchas.md"
    elif sec == "decisions":
        target = VIKING_DP_ROOT / "decisions" / (Path(name).name if name else ".overview.md")
    elif sec == "tasks":
        target = VIKING_DP_ROOT / "tasks" / (Path(name).name if name else ".overview.md")
    elif sec == "pod":
        safe = Path(name).name
        if safe and not safe.endswith(".md"):
            safe += ".md"
        target = VIKING_DP_ROOT / "pods" / safe
    elif sec == "resource":
        if not name:
            target = VIKING_RES_ROOT / ".overview.md"
        else:
            cand = (VIKING_RES_ROOT / name).resolve()
            if str(cand).startswith(str(VIKING_RES_ROOT.resolve())):
                target = cand / ".overview.md" if cand.is_dir() else cand

    if not target or not target.is_file():
        raise FileNotFoundError(f"OpenViking entry not found for section={sec!r}, name={name!r}")

    text = target.read_text(encoding="utf-8", errors="replace")
    return {
        "path": str(target),
        "truncated": len(text) > max_chars,
        "content": text[:max_chars],
    }


def remember_in_openviking(title: str, details: str, category: str = "tasks") -> dict[str, Any]:
    allowed = {"tasks", "decisions", "gotchas"}
    cat = category if category in allowed else "tasks"
    if not Path(OV_BIN).is_file():
        raise FileNotFoundError(f"ov CLI not found at {OV_BIN}")
    proc = subprocess.run(
        [OV_BIN, "remember", title.strip(), details.strip(), cat],
        capture_output=True,
        text=True,
        timeout=20,
    )
    return {
        "ok": proc.returncode == 0,
        "category": cat,
        "stdout": (proc.stdout or "").strip(),
        "stderr": (proc.stderr or "").strip(),
    }


def run_graphify_query(query: str, mode: str = "query", target_node: str = "") -> dict[str, Any]:
    if not Path(GRAPHIFY_BIN).is_file():
        raise FileNotFoundError(f"graphify CLI not found at {GRAPHIFY_BIN}")
    if mode == "path" and target_node.strip():
        cmd = [GRAPHIFY_BIN, "path", query.strip(), target_node.strip()]
    elif mode == "explain":
        cmd = [GRAPHIFY_BIN, "explain", query.strip()]
    else:
        cmd = [GRAPHIFY_BIN, "query", query.strip()]

    proc = subprocess.run(
        cmd,
        cwd=str(DIETSPREMIUM_ROOT),
        capture_output=True,
        text=True,
        timeout=25,
    )
    return {
        "ok": proc.returncode == 0,
        "command": " ".join(cmd),
        "output": ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[:10000],
    }


def _probe_url(url: str, insecure: bool = False, timeout: int = 3) -> dict[str, Any]:
    ctx = ssl._create_unverified_context() if insecure else None
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return {"up": True, "status": resp.status}
    except Exception as exc:
        return {"up": False, "error": str(exc)[:160]}


def get_system_health_snapshot() -> dict[str, Any]:
    gpu_host = GPU_BASE.replace("/v1", "")
    probes = {
        "dietspremium_dev_web": _probe_url("https://dietspremium.dev.com/", insecure=True),
        "thinkpad_llama_router_18083": _probe_url("http://127.0.0.1:18083/v1/models"),
        "lan_llama_router_18082": _probe_url(f"{GPU_BASE}/models"),
        "local_ai_embedder_8100": _probe_url("http://127.0.0.1:8100/health"),
        "lan_ai_embedder_8100": _probe_url("http://192.168.1.243:8100/health"),
        "gpu_libretranslate_5005": _probe_url("http://192.168.1.243:5005/languages"),
        "opencode_cli": {"up": Path("/home/code33/.local/bin/opencode").is_file() or bool(shutil.which("opencode"))},
        "sd_cli_media_engine": {"up": Path("/var/www/html/ai-models/sd-bin/sd-cli").is_file()},
        "antigravity_cli_agy": {"up": Path("/home/code33/.local/bin/agy").is_file() or bool(shutil.which("agy"))},
    }
    return {
        "project_root": str(DIETSPREMIUM_ROOT),
        "gpu_node": gpu_host,
        "services": probes,
        "platform_pillars": [
            "Diety (178+ szablonów, generator 14-31 dni PRO, grupy krwi ABO, jednostki domowe bez wagi)",
            "Przepisy & Produkty (Nutri-Score, Eco-Score, Indeks glikemiczny, alergeny, interakcje leków/Stack Auditor)",
            "Plany Treningowe (40+ planów periodyzowanych, 4 poziomy trudności, ćwiczenia & zestawy)",
            "E-booki (7 kanałów: DietsPremium, Amazon KDP, Empik, Publio, Legimi, Google Play, Apple Books)",
            "Sklep Dropshipping (/sklep, /online-shop, /shop — CJ Dropshipping + 13 sezonowych kampanii)",
            "Strefa Kobiet & Ciąży (kalendarz płodności BBT, bezpieczeństwo żywności w ciąży, RODO Art. 9)",
            "B2B dla Dietetyków, Trenerów i Studiów (Trener Professional, Studio Professional, kartoteki, PDF z logo)",
            "AI & Integracje (Vision AI /szukaj-obrazem, MCP v2 /_mcp/* dla Claude/ChatGPT/Gemini, REST API v1)",
            "9 wersji językowych (PL, DE, EN, FR, NL, CZ, AT, CH, LU)",
        ],
    }
