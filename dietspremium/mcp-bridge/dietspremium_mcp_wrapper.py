#!/usr/bin/env python3
"""Zero-Secret Launcher for the local DietsPremium MCP v2 stdio bridge.

Reads the `dietspremium` server entry dynamically from the project's
`.agents/mcp_config.json` at runtime so OpenMausBot's config.json never needs
to duplicate or store any DietsPremium DEV MCP API token. Resolves the installed
`dietspremium-mcp` binary from OpenMausBot's `.runtime/dietspremium-mcp` first.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

OPENMAUSBOT_ROOT = Path(__file__).resolve().parent.parent.parent
DIETSPREMIUM_ROOT = Path(
    os.environ.get("DIETSPREMIUM_ROOT", "/home/code33/Projects/dietspremium/html")
)
MCP_CONFIG = Path(
    os.environ.get(
        "DIETSPREMIUM_MCP_CONFIG",
        str(DIETSPREMIUM_ROOT / ".agents" / "mcp_config.json"),
    )
)
RUNTIME_MCP_JS = (
    OPENMAUSBOT_ROOT
    / ".runtime"
    / "dietspremium-mcp"
    / "node_modules"
    / "dietspremium-mcp"
    / "bin"
    / "mcp.js"
)
REPO_MCP_JS = DIETSPREMIUM_ROOT / "dietspremium-mcp" / "bin" / "mcp.js"


def _resolve_mcp_js(configured: str) -> str:
    if Path(configured).is_file():
        return configured
    if RUNTIME_MCP_JS.is_file():
        return str(RUNTIME_MCP_JS)
    if REPO_MCP_JS.is_file():
        return str(REPO_MCP_JS)
    return configured


def main() -> None:
    if not MCP_CONFIG.is_file():
        sys.stderr.write(f"[dietspremium-mcp-wrapper] Missing config: {MCP_CONFIG}\n")
        sys.exit(1)

    cfg = json.loads(MCP_CONFIG.read_text(encoding="utf-8"))
    entry = cfg.get("mcpServers", {}).get("dietspremium")
    if not entry or not entry.get("command"):
        sys.stderr.write("[dietspremium-mcp-wrapper] No `dietspremium` server in mcp_config.json\n")
        sys.exit(1)

    command = str(entry["command"])
    args = [str(a) for a in entry.get("args", [])]
    if args and args[0].endswith("mcp.js"):
        args[0] = _resolve_mcp_js(args[0])

    env = os.environ.copy()
    env.setdefault("NODE_TLS_REJECT_UNAUTHORIZED", "0")
    for k, v in (entry.get("env") or {}).items():
        env[str(k)] = str(v)

    os.execvpe(command, [command, *args], env)


if __name__ == "__main__":
    main()
