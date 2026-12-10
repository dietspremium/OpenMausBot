#!/usr/bin/env python3
"""Antigravity CLI (`agy`) & Specification Dispatcher for OpenMausBot.

Allows the OpenMausBot assistant to:
1. List existing Antigravity conversations and open DietsPremium specs.
2. Create structured task specifications in `.agents/specifications/<slug>.md`.
3. Dispatch tasks directly into Google Antigravity CLI (`agy -p ...`) safely
   (defaults to read-only `plan` mode unless `accept-edits` is explicitly chosen;
   never uses `--dangerously-skip-permissions`).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DIETSPREMIUM_ROOT = Path(os.environ.get("DIETSPREMIUM_ROOT", "/home/code33/Projects/dietspremium/html"))
SPECS_DIR = DIETSPREMIUM_ROOT / ".agents" / "specifications"
AGY_BIN = os.environ.get("ANTIGRAVITY_CLI_BIN") or shutil.which("agy") or "/home/code33/.local/bin/agy"

ALLOWED_MODES = {"plan", "accept-edits"}
ALLOWED_EFFORTS = {"low", "medium", "high", "xhigh"}


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:64] or "task"


def list_antigravity_state(limit: int = 15) -> dict[str, Any]:
    agy_exists = Path(AGY_BIN).is_file()
    conversations_output = ""
    if agy_exists:
        try:
            proc = subprocess.run(
                [AGY_BIN, "conversations", "list"],
                cwd=str(DIETSPREMIUM_ROOT),
                capture_output=True,
                text=True,
                timeout=15,
            )
            lines = [ln for ln in (proc.stdout or proc.stderr).splitlines() if ln.strip()]
            conversations_output = "\n".join(lines[: max(1, min(limit, 50))])
        except Exception as exc:
            conversations_output = f"Unable to list agy conversations: {exc}"

    specs: list[dict[str, Any]] = []
    if SPECS_DIR.is_dir():
        for md in sorted(SPECS_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
            specs.append({
                "file": md.name,
                "path": str(md),
                "modified_utc": datetime.fromtimestamp(md.stat().st_mtime, tz=timezone.utc).isoformat(),
                "size_bytes": md.stat().st_size,
            })

    return {
        "agy_bin": AGY_BIN,
        "agy_available": agy_exists,
        "workspace_root": str(DIETSPREMIUM_ROOT),
        "open_specifications": specs,
        "recent_conversations": conversations_output,
    }


def create_task_specification(
    title: str,
    objective: str,
    requirements: list[str],
    affected_areas: list[str] | None = None,
    acceptance_criteria: list[str] | None = None,
    source_context: str = "OpenMausBot DietsPremium Command Center",
) -> dict[str, Any]:
    SPECS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    slug = f"{stamp}-{_slugify(title)}"
    spec_path = SPECS_DIR / f"{slug}.md"

    req_lines = "\n".join(f"- {item}" for item in requirements) if requirements else "- (to be refined)"
    area_lines = "\n".join(f"- `{a}`" for a in (affected_areas or [])) or "- To be determined via `graphify query`"
    ac_lines = "\n".join(f"- [ ] {ac}" for ac in (acceptance_criteria or ["Unit/E2E verification passing"]))

    content = (
        f"# Task Specification: {title}\n\n"
        f"- **Created (UTC)**: {datetime.now(timezone.utc).isoformat()}\n"
        f"- **Origin**: {source_context}\n"
        f"- **Target Workspace**: `{DIETSPREMIUM_ROOT}`\n"
        f"- **Status**: Ready for Antigravity execution\n\n"
        f"## Objective\n\n{objective.strip()}\n\n"
        f"## Requirements\n\n{req_lines}\n\n"
        f"## Affected Areas / Modules\n\n{area_lines}\n\n"
        f"## Acceptance Criteria\n\n{ac_lines}\n"
    )
    spec_path.write_text(content, encoding="utf-8")
    return {
        "created": True,
        "slug": slug,
        "spec_path": str(spec_path),
        "next_step": (
            f"Specification saved. You can open it in Antigravity IDE or call "
            f"`antigravity_dispatch_task` referencing `{spec_path}`."
        ),
    }


def dispatch_task_to_antigravity(
    prompt: str,
    mode: str = "plan",
    effort: str = "medium",
    model: str = "",
    cwd: str = "",
    timeout_seconds: int = 240,
    dry_run: bool = False,
) -> dict[str, Any]:
    if not Path(AGY_BIN).is_file():
        raise FileNotFoundError(f"Antigravity CLI (`agy`) not found at {AGY_BIN}")

    target_dir = Path(cwd).resolve() if cwd.strip() else DIETSPREMIUM_ROOT
    if not target_dir.is_dir():
        raise FileNotFoundError(f"Target workspace does not exist: {target_dir}")

    clean_mode = mode if mode in ALLOWED_MODES else "plan"
    clean_effort = effort if effort in ALLOWED_EFFORTS else "medium"
    timeout_clamped = max(30, min(int(timeout_seconds), 600))

    cmd = [
        AGY_BIN,
        "--print",
        "--mode",
        clean_mode,
        "--effort",
        clean_effort,
        "--output-format",
        "json",
        "--print-timeout",
        f"{timeout_clamped}s",
    ]
    if model.strip():
        cmd.extend(["--model", model.strip()])
    cmd.append(prompt.strip())

    if dry_run:
        return {
            "dry_run": True,
            "workspace": str(target_dir),
            "mode": clean_mode,
            "effort": clean_effort,
            "command_preview": cmd[:-1] + [f"<prompt:{len(prompt)} chars>"],
        }

    proc = subprocess.run(
        cmd,
        cwd=str(target_dir),
        capture_output=True,
        text=True,
        timeout=timeout_clamped + 15,
    )
    stdout = (proc.stdout or "").strip()
    stderr = (proc.stderr or "").strip()
    parsed: Any = None
    if stdout:
        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError:
            parsed = stdout[:12000]

    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "mode": clean_mode,
        "workspace": str(target_dir),
        "result": parsed,
        "stderr": stderr[:2000] if stderr else "",
    }
