#!/usr/bin/env python3
"""Local Agent & Pipeline Clients for DietsPremium OpenMausBot MCP Bridge.

Zero-cloud-token delegation layer allowing OpenMausBot (Marvis / DietsPremium Strateg) to:
1. Delegate coding tasks (PHP/Symfony/Twig/TS/Java Android/tests) to local `OpenCode` CLI
   running on the user's two local GPU servers (`thinkpad :18083` & `LAN .243 :18082`).
2. Run local Recipe / Food / DietTemplate extraction (`local_entity_pipeline.py`).
3. Run ALL 13 canonical MiroFish cohorts (136 personas) Dual-Model audits (`run_entity_all_cohorts_audit.py`).
4. Generate Apache 2.0 studio photos (`Z-Image-Turbo`) and anatomical exercise muscle videos (`FastWan2.2-TI2V-5B`).
5. Maintain, deduplicate, commit, and push `/var/www/html/openviking` memory cleanly.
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
WORKSTATION_ROOT = Path("/home/code33/Projects/dietspremium")
OPENVIKING_DIR = Path(os.environ.get("OPENVIKING_DIR", "/var/www/html/openviking"))
AI_MODELS_DIR = Path("/var/www/html/ai-models")
MIROLAB_DIR = Path("/var/www/html/mirolab")
MIROLAB_PYTHON = MIROLAB_DIR / ".venv" / "bin" / "python"
MIROFISH_SCRIPTS = MIROLAB_DIR / "mirolab"

# Canonical DietsPremium Multi-Repo Workspace Map (6 Core Repos + 7 Submodules + Mobile Flutter + Local AI Runtimes)
REPOS_REGISTRY: dict[str, dict[str, str]] = {
    "dietspremium": {
        "path": "/home/code33/Projects/dietspremium/html",
        "kind": "core_repo",
        "role": "Main Web App (Symfony 8.2, PHP 8.5, React 19, Tailwind, EasyAdmin 5, FlexAdmin, WebMCP, /_mcp, API v1)",
        "safety": "Never run bare git status over SFTP; APP_ENV=test on dietspremium-test; 9 locales zero |default.",
    },
    "server": {
        "path": "/home/code33/Projects/dietspremium/server",
        "kind": "core_repo",
        "role": "Production & Dev Infrastructure (Docker Compose, K8s, Nginx WAF, Grafana, Cloudflare, SAML)",
        "safety": "Zero secrets (.env.local, .env.secrets, .runtime/, saml/*.key, saml/*.crt).",
    },
    "libretranslate": {
        "path": "/var/www/html/libretranslate",
        "kind": "core_repo",
        "role": "9-Locale Translation Engine (OPUS-MT / Argos) & Local Translation Training Studio",
        "safety": "Respect slim-repo exclusions in /var/www/html/libretranslate/AGENTS.md; <=10MB push batches.",
    },
    "openviking": {
        "path": "/var/www/html/openviking",
        "kind": "core_repo",
        "role": "Shared Infinite Context & Memory DB (session_handoff.md, decisions.md, entity resources)",
        "safety": "Zero secrets; never commit .env, config/ov.conf, *.lock, workspace/_system/, workspace/vectordb/.",
    },
    "mirofish": {
        "path": "/var/www/html/mirolab",
        "kind": "core_repo",
        "role": "MiroLab 3-Layer Engine — 25,000 Personas (40% Internal 10k / 60% External 15k), System 1 Laya + System 2 TinyTroupe Vision + System 3 Loop",
        "safety": "Never commit .env, backend/uploads/, backend/logs/, pdf_renders/, node_modules/.",
    },
    "openmausbot": {
        "path": "/var/www/html/OpenMausBot",
        "kind": "core_repo",
        "role": "Marvis / OpenMausBot Command Center, MCP Bridge (dietspremium-ops) & Mobile PWA/Voice UI",
        "safety": "Never commit .runtime/, .env, tokens, or secrets.",
    },
    "mobile": {
        "path": "/home/code33/Projects/dietspremium/mobile",
        "kind": "planned_core_repo",
        "role": "Dedicated Native Mobile App Android & iOS (Flutter/Dart #1 CEO preference, 1,000-Engineer Guild)",
        "safety": "Keep clean isolated repo outside html/; zero hardcoded API/keystore secrets.",
    },
    "android": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-android",
        "kind": "submodule",
        "role": "Current Hybrid Android App (Capacitor + Native Java Bridge)",
        "safety": "Commit & push submodule before parent dietspremium repo.",
    },
    "mcp": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-mcp",
        "kind": "submodule",
        "role": "Official DietsPremium MCP v2 npm package & stdio bridge",
        "safety": "Commit & push submodule before parent dietspremium repo.",
    },
    "files": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-files",
        "kind": "submodule",
        "role": "Flat entity staging (entities-to-add/{recipes,foods,...}) & reference catalogs (foods.json, categories.json)",
        "safety": "Keep flat directory; NEVER move imported JSONs into imported/.",
    },
    "products": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-products",
        "kind": "submodule",
        "role": "Shop products & catalog datasets",
        "safety": "Commit & push submodule before parent dietspremium repo.",
    },
    "doctrine-behaviors": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-DoctrineBehaviors",
        "kind": "submodule",
        "role": "PHP 8.5 / Symfony 8.2 DoctrineBehaviors fork",
        "safety": "Commit & push submodule before parent dietspremium repo.",
    },
    "elastica": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-Elastica",
        "kind": "submodule",
        "role": "OpenSearch / Elastica PHP client fork",
        "safety": "Commit & push submodule before parent dietspremium repo.",
    },
    "fos-elastica": {
        "path": "/home/code33/Projects/dietspremium/html/dietspremium-FOSElasticaBundle",
        "kind": "submodule",
        "role": "FOSElasticaBundle Symfony 8.2 fork",
        "safety": "Commit & push submodule before parent dietspremium repo.",
    },
    "ai-models": {
        "path": "/var/www/html/ai-models",
        "kind": "runtime_dir",
        "role": "Local GPU LLM router (:18083), sd-cli, media_gen.py (Z-Image-Turbo/FastWan2.2 Mode A), local_entity_pipeline.py",
        "safety": "Scripts backed up by backup.sh to system/ai-models-scripts/; GGUF weights stay outside Git.",
    },
    "ai-embedder": {
        "path": "/var/www/html/ai-embedder",
        "kind": "runtime_dir",
        "role": "Local Embedding Server (:8100, google/embeddinggemma-2 512d) for OpenSearch k-NN & Cohort 13 Layer 1.5",
        "safety": "Local inference runtime.",
    },
    "workstation": {
        "path": "/home/code33/Projects/dietspremium",
        "kind": "host_scripts",
        "role": "Host setup & disaster recovery (install.sh, backup.sh, DDEV/K8s setup, desktop launchers)",
        "safety": "Keep install.sh & backup.sh synchronized after every infra/tool change.",
    },
}


def resolve_repo_path(repo: str = "", cwd: str = "") -> Path:
    if repo.strip():
        key = repo.strip().lower()
        if key in REPOS_REGISTRY:
            return Path(REPOS_REGISTRY[key]["path"])
        raise ValueError(f"Unknown repo alias '{repo}'. Valid aliases: {sorted(REPOS_REGISTRY.keys())}")
    return Path(cwd).resolve() if cwd.strip() else DIETSPREMIUM_ROOT


def list_workspace_repos(include_git_status: bool = True) -> dict[str, Any]:
    """Return full DietsPremium multi-repo map with live branch, remote, and dirty-file counts."""
    items: list[dict[str, Any]] = []
    for alias, meta in REPOS_REGISTRY.items():
        p = Path(meta["path"])
        exists = p.is_dir()
        entry: dict[str, Any] = {
            "alias": alias,
            "path": meta["path"],
            "kind": meta["kind"],
            "exists": exists,
            "role": meta["role"],
            "safety": meta["safety"],
        }
        if include_git_status and exists and (p / ".git").exists():
            try:
                br = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(p), capture_output=True, text=True, timeout=5)
                st = subprocess.run(["git", "status", "--porcelain"], cwd=str(p), capture_output=True, text=True, timeout=8)
                dirty_lines = [ln for ln in (st.stdout or "").splitlines() if ln.strip()]
                entry["branch"] = (br.stdout or "").strip()
                entry["dirty_count"] = len(dirty_lines)
                entry["dirty_preview"] = dirty_lines[:8]
            except Exception as exc:
                entry["git_error"] = str(exc)[:120]
        items.append(entry)
    return {
        "total_entries": len(items),
        "core_repos": [x["alias"] for x in items if x["kind"] == "core_repo"],
        "submodules": [x["alias"] for x in items if x["kind"] == "submodule"],
        "repos": items,
    }

OPENCODE_BIN = shutil.which("opencode") or "/home/code33/.local/bin/opencode"
if not Path(OPENCODE_BIN).is_file():
    OPENCODE_BIN = "/home/code33/.opencode/bin/opencode"


def _detect_local_vram_gb() -> int:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
            text=True,
            timeout=5,
        )
        return sum(int(x.strip()) for x in out.splitlines() if x.strip().isdigit()) // 1024
    except Exception:
        return 8


def _pick_opencode_model(role: str = "coder", explicit_model: str = "") -> str:
    if explicit_model.strip():
        return explicit_model.strip()
    vram_gb = _detect_local_vram_gb()
    if vram_gb >= 15:
        if role == "architect":
            return "thinkpad/Qwen4-35B-A3B-UD-IQ4_XS"
        if role == "medical":
            return "thinkpad/medgemma-2-26B-A4B-it-UD-Q4_K_XL"
        return "thinkpad/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL"
    # 8GB Dual-Laptop mode: offload coding to LAN .243 or local 9B
    if role == "medical":
        return "thinkpad/Qwen3.5-9B-Medical-Q4_K_M"
    return "lan243/Qwen3.5-9B-Q4_K_M"


def delegate_to_opencode(
    prompt: str,
    repo: str = "",
    cwd: str = "",
    role: str = "coder",
    model: str = "",
    timeout_seconds: int = 300,
) -> dict[str, Any]:
    """Delegate a coding, refactoring, or debugging task to local OpenCode CLI (0 cloud tokens) in ANY DietsPremium repo."""
    if not Path(OPENCODE_BIN).is_file():
        raise FileNotFoundError(f"OpenCode CLI not found at {OPENCODE_BIN}")

    work_dir = resolve_repo_path(repo=repo, cwd=cwd)
    if not work_dir.is_dir():
        raise FileNotFoundError(f"Working directory does not exist: {work_dir} (alias={repo!r})")

    chosen_model = _pick_opencode_model(role=role, explicit_model=model)
    timeout_clamped = max(30, min(int(timeout_seconds), 900))
    cmd = [OPENCODE_BIN, "run", "-m", chosen_model, prompt.strip()]

    env = os.environ.copy()
    env["PATH"] = f"{Path.home()}/.opencode/bin:{Path.home()}/.local/bin:{env.get('PATH', '')}"

    try:
        proc = subprocess.run(
            cmd,
            cwd=str(work_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_clamped,
        )
        stdout = (proc.stdout or "").strip()
        stderr = (proc.stderr or "").strip()
        ok = proc.returncode == 0
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "model": chosen_model,
            "cwd": str(work_dir),
            "timed_out": True,
            "needs_antigravity_escalation": True,
            "reason": f"Local OpenCode timed out after {timeout_clamped}s — consider escalating complex multi-file work to Antigravity CLI (`antigravity_dispatch_task`).",
            "partial_output": (exc.stdout or "")[-4000:] if isinstance(exc.stdout, str) else "",
        }

    # Lightweight diff stat only if work_dir is a local git repo (never SFTP)
    diff_stat = ""
    if str(work_dir).startswith(("/home/code33/Projects/", "/var/www/html/")):
        try:
            g = subprocess.run(
                ["git", "diff", "--stat"],
                cwd=str(work_dir),
                capture_output=True,
                text=True,
                timeout=8,
            )
            diff_stat = (g.stdout or "").strip()[:3000]
        except Exception:
            pass

    return {
        "ok": ok,
        "exit_code": proc.returncode,
        "model": chosen_model,
        "vram_local_gb": _detect_local_vram_gb(),
        "cwd": str(work_dir),
        "output": stdout[-12000:],
        "stderr": stderr[-2000:] if stderr else "",
        "git_diff_stat": diff_stat,
        "needs_antigravity_escalation": not ok,
    }


def run_local_entity_pipeline(
    entity: str,
    input_path: str,
    writer_id: int = 20,
    mode: str = "auto",
    save_final: bool = False,
    skip_photo: bool = False,
) -> dict[str, Any]:
    """Run 100% local screenshot/PDF -> DietsPremium JSON + Z-Image-Turbo photo + Cohort 13 Gate."""
    script = AI_MODELS_DIR / "local_entity_pipeline.py"
    cmd = [
        "python3",
        str(script),
        "--entity",
        entity.strip().lower(),
        "--input",
        input_path.strip(),
        "--writer-id",
        str(int(writer_id)),
        "--mode",
        mode.strip(),
    ]
    if save_final:
        cmd.append("--save-final")
    if skip_photo:
        cmd.append("--skip-photo")

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
    summary: Any = None
    m = re.search(r"=== PIPELINE SUMMARY ===\s*(\{.*\})", combined, flags=re.DOTALL)
    if m:
        try:
            summary = json.loads(m.group(1))
        except Exception:
            summary = None

    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "summary": summary,
        "tail_log": combined[-5000:],
    }


def run_all13_cohorts_entity_audit(
    candidate_json: str,
    image_path: str = "",
    mode: str = "auto",
) -> dict[str, Any]:
    """Run ALL 13 canonical MiroFish cohorts (136 personas) Dual-Model audit on a staged entity."""
    script = MIROFISH_SCRIPTS / "run_entity_all_cohorts_audit.py"
    cand = Path(candidate_json).resolve()
    out_path = cand.with_name(f"all_13_cohorts_{mode}_verdict.json")
    cmd = [
        "python3",
        str(script),
        "--candidate-json",
        str(cand),
        "--mode",
        mode.strip(),
        "--out",
        str(out_path),
    ]
    if image_path.strip():
        cmd.extend(["--image", image_path.strip()])

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    verdict = json.loads(out_path.read_text(encoding="utf-8")) if out_path.is_file() else None
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "verdict_path": str(out_path),
        "overall_consensus_pct": verdict.get("overall_consensus_pct") if isinstance(verdict, dict) else None,
        "photo_vision_pct": (verdict.get("photo_vision_audit") or {}).get("consensus_pct") if isinstance(verdict, dict) else None,
        "cohorts_summary": [
            {
                "cohort": c["cohort_id"],
                "pct": c["consensus_pct"],
                "top_issues": c.get("issues_merged", [])[:2],
                "recommendation": c.get("recommendation", ""),
            }
            for c in (verdict.get("cohorts") or [])
        ]
        if isinstance(verdict, dict)
        else [],
        "tail_log": ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-3000:],
    }


def generate_local_media(
    kind: str,
    prompt_or_exercise: str,
    output_path: str,
    style: str = "dish",
    muscle: str = "",
    start_image: str = "",
) -> dict[str, Any]:
    """Generate 100% local Apache 2.0 studio photos (Z-Image-Turbo) or anatomical muscle videos (FastWan2.2)."""
    script = AI_MODELS_DIR / "media_gen.py"
    if kind == "exercise-video":
        cmd = [
            "python3",
            str(script),
            "exercise-video",
            "--exercise",
            prompt_or_exercise.strip(),
            "--out",
            output_path.strip(),
        ]
        if muscle.strip():
            cmd.extend(["--muscle", muscle.strip()])
        if start_image.strip():
            cmd.extend(["--start-image", start_image.strip()])
        timeout = 900
    else:
        cmd = [
            "python3",
            str(script),
            "photo",
            "--prompt",
            prompt_or_exercise.strip(),
            "--style",
            style.strip(),
            "--out",
            output_path.strip(),
        ]
        timeout = 300

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    out_p = Path(output_path)
    return {
        "ok": proc.returncode == 0 and out_p.is_file(),
        "exit_code": proc.returncode,
        "output_path": str(out_p),
        "size_kb": (out_p.stat().st_size // 1024) if out_p.is_file() else 0,
        "tail_log": ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-2500:],
    }


def maintain_and_push_openviking(
    handoff_summary: str = "",
    decision_title: str = "",
    decision_details: str = "",
    commit_message: str = "",
    push_to_github: bool = True,
) -> dict[str, Any]:
    """Keep OpenViking lean and organized: overwrite session_handoff.md in-place, optionally record a concise decision, and git push."""
    mem_dir = OPENVIKING_DIR / "workspace" / "viking" / "user" / "dietspremium" / "memories"
    mem_dir.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    updated_files: list[str] = []

    if handoff_summary.strip():
        handoff_path = mem_dir / "session_handoff.md"
        body = (
            f"# DietsPremium Active Session Handoff (Marvis / OpenMausBot + Antigravity)\n\n"
            f"_Last updated: {now_iso}_\n\n"
            f"{handoff_summary.strip()}\n"
        )
        handoff_path.write_text(body, encoding="utf-8")
        updated_files.append(str(handoff_path))

    if decision_title.strip() and decision_details.strip():
        dec_path = mem_dir / "decisions.md"
        existing = dec_path.read_text(encoding="utf-8") if dec_path.is_file() else "# DietsPremium Business & Architecture Decisions\n\n"
        entry = f"\n## [{now_iso}] {decision_title.strip()}\n\n{decision_details.strip()}\n"
        # Cap decisions.md to last 40 KB to keep OpenViking lean and fast
        combined = existing + entry
        if len(combined) > 40000:
            combined = "# DietsPremium Business & Architecture Decisions (Compacted)\n\n" + combined[-36000:]
        dec_path.write_text(combined, encoding="utf-8")
        updated_files.append(str(dec_path))

    git_result: dict[str, Any] = {"pushed": False, "note": "push_to_github=False"}
    if push_to_github and (OPENVIKING_DIR / ".git").is_dir():
        try:
            st = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=str(OPENVIKING_DIR),
                capture_output=True,
                text=True,
                timeout=10,
            )
            if (st.stdout or "").strip():
                subprocess.run(["git", "add", "."], cwd=str(OPENVIKING_DIR), check=True, timeout=10)
                msg = commit_message.strip() or f"chore(memory): tidy OpenViking handoff & decisions ({now_iso})"
                subprocess.run(["git", "commit", "-m", msg], cwd=str(OPENVIKING_DIR), check=True, timeout=15)
            p = subprocess.run(
                ["git", "push"],
                cwd=str(OPENVIKING_DIR),
                capture_output=True,
                text=True,
                timeout=30,
            )
            git_result = {
                "pushed": p.returncode == 0,
                "stdout": (p.stdout or "").strip(),
                "stderr": (p.stderr or "").strip(),
            }
        except Exception as exc:
            git_result = {"pushed": False, "error": str(exc)}

    return {
        "ok": True,
        "updated_files": updated_files,
        "git": git_result,
    }


def run_enterprise_smart_audit(
    content: str,
    division: str = "",
    image_path: str = "",
    mode: str = "auto",
    plan_only: bool = False,
) -> dict[str, Any]:
    """
    Auto-route any task, feature, entity, UI screenshot, or Android/iOS mobile screen
    through the 10,000-Specialist DietsPremium Virtual Enterprise (16 Product Divisions x 14 Guilds).
    """
    script = MIROFISH_SCRIPTS / "run_enterprise_division_audit.py"
    cmd = ["python3", str(script), "--content", content.strip(), "--mode", mode.strip()]
    if division.strip():
        cmd.extend(["--division", division.strip()])
    if image_path.strip():
        cmd.extend(["--image", image_path.strip()])
    if plan_only:
        cmd.append("--plan-only")
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else {
            "ok": False,
            "stderr": (proc.stderr or "")[:2000],
        }

    out_path = Path("/tmp") / f"enterprise_10k_verdict_{int(datetime.now(timezone.utc).timestamp())}.json"
    cmd.extend(["--out", str(out_path)])
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    report = json.loads(out_path.read_text(encoding="utf-8")) if out_path.is_file() else None
    return {
        "ok": proc.returncode == 0,
        "exit_code": proc.returncode,
        "verdict_path": str(out_path),
        "weighted_consensus_pct": report.get("weighted_consensus_pct") if isinstance(report, dict) else None,
        "ready_for_antigravity_final_gate": report.get("ready_for_antigravity_final_gate") if isinstance(report, dict) else False,
        "activated_headcount": (report.get("squad_plan") or {}).get("activated_headcount") if isinstance(report, dict) else None,
        "matched_divisions": (report.get("squad_plan") or {}).get("matched_divisions") if isinstance(report, dict) else [],
        "visual_audit": report.get("visual_audit") if isinstance(report, dict) else None,
        "guild_summary": [
            {
                "guild": g["guild_id"],
                "headcount": g["headcount"],
                "pct": g["consensus_pct"],
                "blockers": g.get("blockers", [])[:2],
                "fixes": g.get("fixes", [])[:2],
            }
            for g in (report.get("guild_verdicts") or [])
        ]
        if isinstance(report, dict)
        else [],
        "tail_log": ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-2500:],
    }
