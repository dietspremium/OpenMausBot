#!/usr/bin/env python3
"""Idempotent, zero-secret OpenMausBot config.json bootstrapper for DietsPremium.

Merges DietsPremium defaults, MCP servers (`dietspremium-ops`, `dietspremium`,
optional `graphify`), LAN GPU OpenAI-compatible provider (192.168.1.243:18082),
and Polish/draft-only global rules without overwriting user credentials or custom
model selections.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("OMB_DATA_DIR", str(ROOT_DIR / ".runtime" / "data")))
CONFIG_PATH = DATA_DIR / "config.json"

DIETSPREMIUM_ROOT = os.environ.get("DIETSPREMIUM_ROOT", "/home/code33/Projects/dietspremium/html")
OPENVIKING_DIR = os.environ.get("OPENVIKING_DIR", "/var/www/html/openviking")
MIROFISH_DIR = os.environ.get("MIROFISH_DIR", "/var/www/html/mirofish-offline")
MIROFISH_LLM_BASE = os.environ.get("MIROFISH_LLM_BASE", "http://192.168.1.243:18082/v1").rstrip("/")
MIROFISH_DEFAULT_MODEL = os.environ.get("MIROFISH_DEFAULT_MODEL", "Qwen3.5-9B-Q4_K_M")

EVERY_BOT_RULES = (
    "ZASADY GLOBALNE DIETSPREMIUM HQ:\n"
    "1. Odpowiadaj po polsku, konkretnie i bez AI slopu.\n"
    "2. TWARDA BLOKADA PUBLIKACJI (DRAFT-ONLY): Nigdy nie publikuj postów ani treści na zewnętrznych "
    "platformach (Facebook, Pinterest, Instagram, LinkedIn, produkcja). Zapisuj wyłącznie szkice przez `campaign_save_draft`.\n"
    "3. ZMIANY W KODZIE: Zanim wyślesz zadanie edycji kodu do Antigravity (`mode=accept-edits`), najpierw utwórz "
    "specyfikację przez `antigravity_create_task_spec` i poczekaj na wyraźną zgodę właściciela.\n"
    "4. WERYFIKACJA: Korzystaj z `openviking_read`, `graphify_query`, `mirofish_audit_text`, `mirofish_rate_photo` "
    "oraz serwera MCP `dietspremium` zamiast zgadywać.\n"
)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT_DIR / ".runtime" / "campaign-drafts").mkdir(parents=True, exist_ok=True)
    (ROOT_DIR / ".runtime" / "competitor-reports").mkdir(parents=True, exist_ok=True)
    (ROOT_DIR / ".runtime" / "logs").mkdir(parents=True, exist_ok=True)

    cfg: dict = {}
    if CONFIG_PATH.is_file():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception as exc:
            sys.stderr.write(f"[bootstrap_config] Warning: invalid existing config.json ({exc}), backing up\n")
            CONFIG_PATH.rename(CONFIG_PATH.with_suffix(".json.bak"))
            cfg = {}

    cfg.setdefault("language", "pl")
    cfg.setdefault("computerName", os.environ.get("OMB_SERVER_NAME", "DietsPremium HQ"))
    cfg.setdefault("everyBotRules", EVERY_BOT_RULES)
    cfg.setdefault("mcp", {"callTimeoutMinutes": 15})

    features = cfg.setdefault("features", {})
    features.setdefault("browser", True)
    features.setdefault("showToolCalls", True)
    features.setdefault("autoRecall", True)
    features.setdefault("parallelRoomJobs", True)
    features.setdefault("acpPlanLines", True)

    # Configure local LAN GPU (llama.cpp on 192.168.1.243:18082) as OpenAI-compatible engine
    if "openaiCompat" not in cfg:
        cfg["openaiCompat"] = {
            "key": "llamacpp",
            "url": MIROFISH_LLM_BASE,
            "model": MIROFISH_DEFAULT_MODEL,
        }

    # Disable & hide Codex / ChatGPT (user explicitly wants Antigravity only, no Codex)
    instances = cfg.setdefault("instances", {})
    instances["codex"] = {"driver": "codex", "enabled": False, "hidden": True}
    instances["chatgpt"] = {
        "driver": "codex",
        "displayName": "ChatGPT plan",
        "config": {"authMode": "chatgpt-plan"},
        "enabled": False,
        "hidden": True,
    }
    antigravity_entry = instances.setdefault("antigravity", {"driver": "antigravityAgent"})
    antigravity_entry["enabled"] = True
    antigravity_entry.pop("hidden", None)

    # Never default new bots to Codex; prefer Antigravity Gemini 4 Neon
    default_sel = cfg.get("defaultModelSelection")
    if not isinstance(default_sel, dict) or default_sel.get("instanceId") in ("codex", "chatgpt"):
        cfg["defaultModelSelection"] = {
            "instanceId": "antigravity",
            "model": "gemini-4-neon",
            "variant": "medium",
        }

    # Wire DietsPremium MCP servers cleanly (zero secrets stored in config.json)
    mcp_servers = cfg.setdefault("mcpServers", {})

    mcp_servers["dietspremium-ops"] = {
        "command": sys.executable,
        "args": [str(ROOT_DIR / "dietspremium" / "mcp-bridge" / "server.py")],
        "env": {
            "DIETSPREMIUM_ROOT": DIETSPREMIUM_ROOT,
            "OPENVIKING_DIR": OPENVIKING_DIR,
            "MIROFISH_DIR": MIROFISH_DIR,
            "MIROFISH_LLM_BASE": MIROFISH_LLM_BASE,
            "OPENMAUSBOT_ROOT": str(ROOT_DIR),
        },
        "enabled": True,
        "resultBudget": 24000,
    }

    dp_mcp_cfg = Path(DIETSPREMIUM_ROOT) / ".agents" / "mcp_config.json"
    if dp_mcp_cfg.is_file():
        mcp_servers["dietspremium"] = {
            "command": sys.executable,
            "args": [str(ROOT_DIR / "dietspremium" / "mcp-bridge" / "dietspremium_mcp_wrapper.py")],
            "env": {
                "DIETSPREMIUM_MCP_CONFIG": str(dp_mcp_cfg),
                "NODE_TLS_REJECT_UNAUTHORIZED": "0",
            },
            "enabled": True,
            "resultBudget": 20000,
        }

    # Remove redundant standalone graphify-mcp entry if present (graphify_query is built into dietspremium-ops)
    mcp_servers.pop("graphify", None)

    tmp_path = CONFIG_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(tmp_path, 0o600)
    tmp_path.replace(CONFIG_PATH)

    print(f"[bootstrap_config] Updated {CONFIG_PATH} (MCP servers: {', '.join(sorted(mcp_servers.keys()))})")


if __name__ == "__main__":
    main()
