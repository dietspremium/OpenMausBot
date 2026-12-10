#!/usr/bin/env python3
"""DietsPremium Ops MCP Server (JSON-RPC 2.0 over stdio, zero external SDK deps).

Exposes DietsPremium's operational superpowers to OpenMausBot:
- MiroFish Offline 13-Cohort Text & System Audits (LAN GPU 192.168.1.243:18082)
- MiroFish Multimodal Photo Rating (Pillow forensics + Vision + 13-Cohort GPU)
- Antigravity CLI (`agy`) Task & Specification Dispatch
- OpenViking Infinite Memory + Graphify AST Architecture Queries
- Draft-Only Campaign Brainstorming & Post Storage (zero auto-publishing)
"""

from __future__ import annotations

import json
import sys
import traceback
from typing import Any, Callable

from antigravity_client import (
    create_task_specification,
    dispatch_task_to_antigravity,
    list_antigravity_state,
)
from campaign_client import (
    get_campaign_catalog_context,
    list_campaign_drafts,
    save_campaign_draft,
)
from context_client import (
    get_system_health_snapshot,
    read_openviking_context,
    remember_in_openviking,
    run_graphify_query,
)
from local_agents_client import (
    delegate_to_opencode,
    generate_local_media,
    list_workspace_repos,
    maintain_and_push_openviking,
    resolve_repo_path,
    run_all13_cohorts_entity_audit,
    run_enterprise_smart_audit,
    run_local_entity_pipeline,
)
from mirofish_client import (
    audit_text_with_cohorts,
    list_cohorts_and_verdicts,
    rate_photo_with_mirofish,
    read_verdict_file,
)

SERVER_INFO = {
    "name": "dietspremium-ops",
    "version": "1.0.0",
}

PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "mirofish_list_cohorts",
        "description": (
            "List all 13 canonical DietsPremium MiroFish Offline audience cohorts (136 personas across B2C, B2B, "
            "UX/CRO/SEO/WCAG, Investors, Legal/UOKiK/RODO, Copyright/Plagiarism), active GPU model on 192.168.1.243:18082, "
            "and recent historical verdict JSON files."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "mirofish_audit_text",
        "description": (
            "Run a live MiroFish Offline multi-cohort audience audit on DietsPremium copy, system/feature ideas, "
            "landing page concepts, pricing, or social media campaign posts using the local GPU node (192.168.1.243:18082). "
            "Returns per-cohort scores (0-100), spokesperson feedback, flaws, and actionable fixes."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Text, feature proposal, webpage copy, or campaign post to evaluate."},
                "context_type": {
                    "type": "string",
                    "description": "Type of artifact: campaign_post, webpage_copy, system_feature, pricing, faq, ebook, or competitor_counter.",
                    "default": "campaign_post",
                },
                "goal": {"type": "string", "description": "Specific evaluation criteria or question for the cohorts."},
                "preset": {
                    "type": "string",
                    "enum": ["quick4", "marketing", "core10", "all12", "all13"],
                    "description": "Cohort preset (quick4=~10s brainstorm, marketing=8 key cohorts, core10, all12, all13).",
                    "default": "marketing",
                },
                "cohort_numbers": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 1, "maximum": 13},
                    "description": "Optional explicit cohort numbers (1..13); overrides preset when provided.",
                },
                "preferred_model": {"type": "string", "description": "Optional llama-server model ID override."},
            },
            "required": ["content"],
        },
    },
    {
        "name": "mirofish_rate_photo",
        "description": (
            "Evaluate a photo, hero image, diet/ebook cover, product shot, or social media graphic with MiroFish Offline: "
            "combines Pillow pixel/WCAG/EXIF forensics + Vision LLM pixel inspection + multi-cohort MiroFish GPU scoring."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "image_path": {"type": "string", "description": "Absolute local file path to the image (.jpg, .png, .webp)."},
                "context_type": {
                    "type": "string",
                    "description": "Image purpose: social_media_card, homepage_hero, diet_cover, ebook_cover, shop_product, or ad_creative.",
                    "default": "social_media_card",
                },
                "goal": {"type": "string", "description": "What the photo should achieve for DietsPremium."},
                "visual_description": {
                    "type": "string",
                    "description": "Optional visual description observed directly by the assistant when inspecting the user's attached image.",
                },
                "preset": {
                    "type": "string",
                    "enum": ["quick4", "marketing", "core10", "all12", "all13"],
                    "default": "marketing",
                },
                "cohort_numbers": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 1, "maximum": 13},
                },
            },
            "required": ["image_path"],
        },
    },
    {
        "name": "mirofish_read_verdict",
        "description": "Read an existing historical MiroFish verdict JSON file from /var/www/html/mirofish-offline/.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filename": {"type": "string", "description": "Exact JSON filename from mirofish_list_cohorts."},
                "max_chars": {"type": "integer", "default": 12000},
            },
            "required": ["filename"],
        },
    },
    {
        "name": "openviking_read",
        "description": (
            "Read DietsPremium's OpenViking Infinite Memory (L0/L1/L2 context: overview, gotchas, decisions, tasks, "
            "thematic pods, or architecture resources) before analyzing the system or planning changes."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "enum": ["overview", "gotchas", "decisions", "tasks", "pod", "resource"],
                    "default": "overview",
                },
                "name": {"type": "string", "description": "Optional pod filename (e.g. 'shop_and_promotions.md') or resource path."},
                "max_chars": {"type": "integer", "default": 12000},
            },
        },
    },
    {
        "name": "openviking_remember",
        "description": "Persist a confirmed decision, gotcha, or milestone note into DietsPremium OpenViking memory (`ov remember`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "details": {"type": "string"},
                "category": {"type": "string", "enum": ["tasks", "decisions", "gotchas"], "default": "tasks"},
            },
            "required": ["title", "details"],
        },
    },
    {
        "name": "graphify_query",
        "description": "Query DietsPremium's Graphify AST knowledge graph for controllers, entities, services, routes, and impact paths.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Class name, concept, endpoint, or source node."},
                "mode": {"type": "string", "enum": ["query", "path", "explain"], "default": "query"},
                "target_node": {"type": "string", "description": "Required only when mode='path'."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "dietspremium_system_snapshot",
        "description": "Return a live health snapshot of local/LAN DietsPremium services (dev web, OpenViking, GPU llama.cpp, Embedder, LibreTranslate, MiroFish) and all product pillars.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "antigravity_list_state",
        "description": "Check Antigravity CLI (`agy`) availability, recent Antigravity conversations, and open task specifications in `.agents/specifications/`.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 15}},
        },
    },
    {
        "name": "antigravity_create_task_spec",
        "description": (
            "Write a structured task specification markdown file into `/home/code33/Projects/dietspremium/html/.agents/specifications/` "
            "ready for Antigravity IDE or CLI execution. Safe and non-destructive."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "objective": {"type": "string"},
                "requirements": {"type": "array", "items": {"type": "string"}},
                "affected_areas": {"type": "array", "items": {"type": "string"}},
                "acceptance_criteria": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["title", "objective", "requirements"],
        },
    },
    {
        "name": "antigravity_dispatch_task",
        "description": (
            "Send a task directly to the local Antigravity CLI (`agy --print`) on `/home/code33/Projects/dietspremium/html`. "
            "Defaults to read-only `mode='plan'`. Use `mode='accept-edits'` ONLY when the user explicitly approved making code changes."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Actionable task prompt for Antigravity."},
                "repo": {
                    "type": "string",
                    "description": "Optional repo alias: dietspremium, server, libretranslate, openviking, mirofish, openmausbot, mobile, android, mcp, files, products, ai-models, workstation.",
                },
                "mode": {"type": "string", "enum": ["plan", "accept-edits"], "default": "plan"},
                "effort": {"type": "string", "enum": ["low", "medium", "high", "xhigh"], "default": "medium"},
                "model": {"type": "string", "description": "Optional Antigravity model override."},
                "timeout_seconds": {"type": "integer", "default": 240},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "campaign_catalog_context",
        "description": (
            "Get DietsPremium's current product pillars, brand palette rules, 60 social card templates, active channels, "
            "and DRAFT-ONLY publishing guard for brainstorming ad/social campaigns."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "campaign_save_draft",
        "description": (
            "Save a brainstormed campaign plan and social post drafts locally as JSON + Markdown. "
            "HARD-LOCKED DRAFT ONLY — never publishes anything externally."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "campaign_name": {"type": "string"},
                "objective": {"type": "string"},
                "target_cohorts": {"type": "array", "items": {"type": "string"}},
                "posts": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "platform": {"type": "string"},
                            "layout_variant": {"type": "string"},
                            "copy": {"type": "string"},
                            "cta": {"type": "string"},
                        },
                        "required": ["title", "copy"],
                    },
                },
                "notes": {"type": "string"},
            },
            "required": ["campaign_name", "objective", "posts"],
        },
    },
    {
        "name": "campaign_list_drafts",
        "description": "List saved local draft campaigns awaiting review or MiroFish audit.",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 20}},
        },
    },
    {
        "name": "opencode_delegate_task",
        "description": (
            "FIRST-LINE LOCAL CODING TEAM (0 cloud tokens): Delegate PHP/Symfony/Twig/TypeScript/React/Java Android "
            "coding, debugging, refactoring, or tests to local OpenCode CLI running on the user's two local GPU servers "
            "(`thinkpad :18083` Qwen3-Coder-30B/Qwen4-35B on 24GB or `lan243 :18082` Qwen3.5-9B on 8GB). "
            "ALWAYS try local OpenCode FIRST before escalating complex architecture/prod-gate tasks to `antigravity_dispatch_task`."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "prompt": {"type": "string", "description": "Clear coding/debugging/test task instructions."},
                "repo": {
                    "type": "string",
                    "description": "Repo alias: dietspremium, server, libretranslate, openviking, mirofish, openmausbot, mobile, android, mcp, files, products, doctrine-behaviors, elastica, fos-elastica, ai-models, workstation.",
                },
                "cwd": {"type": "string", "description": "Optional explicit path override (used if repo alias omitted)."},
                "role": {"type": "string", "enum": ["coder", "architect", "medical"], "default": "coder"},
                "model": {"type": "string", "description": "Optional explicit provider/model override (e.g. thinkpad/Qwen3-Coder-30B-A3B-Instruct-UD-Q4_K_XL)."},
                "timeout_seconds": {"type": "integer", "default": 300},
            },
            "required": ["prompt"],
        },
    },
    {
        "name": "entity_pipeline_run",
        "description": (
            "100% LOCAL ZERO-CLOUD PIPELINE: Turn a screenshot/photo or PDF page into a schema-complete DietsPremium "
            "recipe, food, or diet-template JSON (DB IDs, Zero-Scale household units, allergens, PL/DE/EN) + Apache 2.0 "
            "studio photo (`Z-Image-Turbo`) + Cohort 13 Legal/IP Gate."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity": {"type": "string", "enum": ["recipe", "food", "diet-template"], "default": "recipe"},
                "input_path": {"type": "string", "description": "Absolute local path to screenshot JPG/PNG or PDF."},
                "writer_id": {"type": "integer", "default": 20},
                "mode": {"type": "string", "enum": ["auto", "8gb-dual", "24gb"], "default": "auto"},
                "save_final": {"type": "boolean", "default": False},
                "skip_photo": {"type": "boolean", "default": False},
            },
            "required": ["input_path"],
        },
    },
    {
        "name": "mirofish_all13_entity_audit",
        "description": (
            "Run ALL 13 canonical MiroFish Offline cohorts (136 personas: Clinical/IO/Pregnancy/DASH/Allergies/B2B "
            "Dietitians/Trainers/B2C/SEO/UX/VC/Legal/IP) + Dual-Vision photo audit on a staged entity JSON using local GPUs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "candidate_json": {"type": "string", "description": "Absolute path to staged entity JSON."},
                "image_path": {"type": "string", "description": "Optional path to generated photo for Dual-Vision audit."},
                "mode": {"type": "string", "enum": ["auto", "8gb-dual", "24gb"], "default": "auto"},
            },
            "required": ["candidate_json"],
        },
    },
    {
        "name": "local_media_generate",
        "description": (
            "Generate 100% local commercial-safe Apache 2.0 media (zero ComfyUI): studio dish/ingredient/anatomy photos "
            "via `Z-Image-Turbo` or instructional muscle-highlight exercise videos via `FastWan2.2-TI2V-5B`."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "kind": {"type": "string", "enum": ["photo", "exercise-video"], "default": "photo"},
                "prompt_or_exercise": {"type": "string", "description": "Dish/photo prompt OR exercise preset (squat, chest_press, pushup, deadlift, bicep_curl, lunge)."},
                "output_path": {"type": "string", "description": "Absolute output .jpg or .mp4 path."},
                "style": {"type": "string", "enum": ["dish", "ingredient", "diet-cover", "anatomy-exercise", "raw"], "default": "dish"},
                "muscle": {"type": "string", "description": "Optional muscle highlight override for exercise-video."},
                "start_image": {"type": "string", "description": "Optional pre-rendered anatomical start-frame .jpg path."},
            },
            "required": ["prompt_or_exercise", "output_path"],
        },
    },
    {
        "name": "openviking_maintain_and_push",
        "description": (
            "Tidy OpenViking memory (`/var/www/html/openviking`), overwrite `session_handoff.md` in-place with active "
            "business/technical context, optionally record a concise permanent decision in `decisions.md` (size-capped), "
            "and commit + push cleanly to GitHub so both OpenMausBot and Antigravity stay 100% synchronized."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "handoff_summary": {"type": "string", "description": "Concise current priorities, WIP state, and open business/tech traps."},
                "decision_title": {"type": "string", "description": "Optional short title of a confirmed decision."},
                "decision_details": {"type": "string", "description": "Optional concise rationale & action points for the decision."},
                "commit_message": {"type": "string", "description": "Optional git commit message."},
                "push_to_github": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "enterprise_smart_route_audit",
        "description": (
            "10,000-SPECIALIST VIRTUAL ENTERPRISE SMART AUTO-ROUTER & DUAL-MODEL AUDITOR: Automatically selects the exact "
            "logically required Product Division(s) (16 divisions covering every DietsPremium entity & Android/iOS mobile app) "
            "and cross-functional Specialist Guilds (Management KISS/DRY/Lego, 1,000-Engineer Guild, Senior UI/UX, Critical QA, "
            "WCAG Disabled Users, Security Hackers, Clinical & Sports Doctors, Dietitians, Trainers/Physio/Athletes, Full Family "
            "Users, Lawyers & Judges, Marketing/SEO, Sales/CRO, VC Investors) and runs a 100% local Dual-Model GPU audit."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Task, feature spec, UI flow, entity draft, or question to route & audit."},
                "division": {"type": "string", "description": "Optional explicit division ID hint (auto-detected if omitted)."},
                "image_path": {"type": "string", "description": "Optional path to UI/mobile screenshot or photo for Dual-Vision audit."},
                "mode": {"type": "string", "enum": ["auto", "8gb-dual", "24gb"], "default": "auto"},
                "plan_only": {"type": "boolean", "default": False, "description": "Set true for instant smart squad routing plan without running LLMs."},
            },
            "required": ["content"],
        },
    },
    {
        "name": "workspace_list_repos",
        "description": (
            "Return the complete DietsPremium Multi-Repo Workspace Map (6 core repos: dietspremium, server, libretranslate, "
            "openviking, mirofish, openmausbot + 7 submodules + planned mobile Flutter repo + ai-models/ai-embedder/workstation) "
            "with live git branch, dirty file count, role, and safety rules."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "include_git_status": {"type": "boolean", "default": True},
            },
        },
    },
]

HANDLERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "mirofish_list_cohorts": lambda _a: list_cohorts_and_verdicts(),
    "mirofish_audit_text": lambda a: audit_text_with_cohorts(
        content=a["content"],
        context_type=a.get("context_type", "campaign_post"),
        goal=a.get(
            "goal",
            "Ocena ciepła komunikacji, zaufania klinicznego, braku AI slopu oraz potencjału konwersji w DietsPremium.",
        ),
        preset=a.get("preset", "marketing"),
        cohort_numbers=a.get("cohort_numbers"),
        preferred_model=a.get("preferred_model", ""),
    ),
    "mirofish_rate_photo": lambda a: rate_photo_with_mirofish(
        image_path=a["image_path"],
        context_type=a.get("context_type", "social_media_card"),
        goal=a.get(
            "goal",
            "Ocena estetyki, zaufania, braku artefaktów AI, zgodności z paletą DietsPremium i konwersji.",
        ),
        visual_description=a.get("visual_description", ""),
        preset=a.get("preset", "marketing"),
        cohort_numbers=a.get("cohort_numbers"),
    ),
    "mirofish_read_verdict": lambda a: read_verdict_file(
        filename=a["filename"],
        max_chars=int(a.get("max_chars", 12000)),
    ),
    "openviking_read": lambda a: read_openviking_context(
        section=a.get("section", "overview"),
        name=a.get("name", ""),
        max_chars=int(a.get("max_chars", 12000)),
    ),
    "openviking_remember": lambda a: remember_in_openviking(
        title=a["title"],
        details=a["details"],
        category=a.get("category", "tasks"),
    ),
    "graphify_query": lambda a: run_graphify_query(
        query=a["query"],
        mode=a.get("mode", "query"),
        target_node=a.get("target_node", ""),
    ),
    "dietspremium_system_snapshot": lambda _a: get_system_health_snapshot(),
    "antigravity_list_state": lambda a: list_antigravity_state(limit=int(a.get("limit", 15))),
    "antigravity_create_task_spec": lambda a: create_task_specification(
        title=a["title"],
        objective=a["objective"],
        requirements=a["requirements"],
        affected_areas=a.get("affected_areas"),
        acceptance_criteria=a.get("acceptance_criteria"),
    ),
    "antigravity_dispatch_task": lambda a: dispatch_task_to_antigravity(
        prompt=a["prompt"],
        mode=a.get("mode", "plan"),
        effort=a.get("effort", "medium"),
        model=a.get("model", ""),
        cwd=str(resolve_repo_path(repo=a.get("repo", ""), cwd=a.get("cwd", ""))) if (a.get("repo") or a.get("cwd")) else "",
        timeout_seconds=int(a.get("timeout_seconds", 240)),
        dry_run=bool(a.get("dry_run", False)),
    ),
    "campaign_catalog_context": lambda _a: get_campaign_catalog_context(),
    "campaign_save_draft": lambda a: save_campaign_draft(
        campaign_name=a["campaign_name"],
        objective=a["objective"],
        target_cohorts=a.get("target_cohorts", []),
        posts=a["posts"],
        notes=a.get("notes", ""),
    ),
    "campaign_list_drafts": lambda a: list_campaign_drafts(limit=int(a.get("limit", 20))),
    "opencode_delegate_task": lambda a: delegate_to_opencode(
        prompt=a["prompt"],
        repo=a.get("repo", ""),
        cwd=a.get("cwd", ""),
        role=a.get("role", "coder"),
        model=a.get("model", ""),
        timeout_seconds=int(a.get("timeout_seconds", 300)),
    ),
    "entity_pipeline_run": lambda a: run_local_entity_pipeline(
        entity=a.get("entity", "recipe"),
        input_path=a["input_path"],
        writer_id=int(a.get("writer_id", 20)),
        mode=a.get("mode", "auto"),
        save_final=bool(a.get("save_final", False)),
        skip_photo=bool(a.get("skip_photo", False)),
    ),
    "mirofish_all13_entity_audit": lambda a: run_all13_cohorts_entity_audit(
        candidate_json=a["candidate_json"],
        image_path=a.get("image_path", ""),
        mode=a.get("mode", "auto"),
    ),
    "local_media_generate": lambda a: generate_local_media(
        kind=a.get("kind", "photo"),
        prompt_or_exercise=a["prompt_or_exercise"],
        output_path=a["output_path"],
        style=a.get("style", "dish"),
        muscle=a.get("muscle", ""),
        start_image=a.get("start_image", ""),
    ),
    "openviking_maintain_and_push": lambda a: maintain_and_push_openviking(
        handoff_summary=a.get("handoff_summary", ""),
        decision_title=a.get("decision_title", ""),
        decision_details=a.get("decision_details", ""),
        commit_message=a.get("commit_message", ""),
        push_to_github=bool(a.get("push_to_github", True)),
    ),
    "enterprise_smart_route_audit": lambda a: run_enterprise_smart_audit(
        content=a["content"],
        division=a.get("division", ""),
        image_path=a.get("image_path", ""),
        mode=a.get("mode", "auto"),
        plan_only=bool(a.get("plan_only", False)),
    ),
    "workspace_list_repos": lambda a: list_workspace_repos(
        include_git_status=bool(a.get("include_git_status", True)),
    ),
}


def _send(obj: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def handle_request(msg: dict[str, Any]) -> dict[str, Any] | None:
    req_id = msg.get("id")
    method = msg.get("method", "")
    params = msg.get("params") or {}

    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None

    if method == "initialize":
        client_version = params.get("protocolVersion", PROTOCOL_VERSION)
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_version if isinstance(client_version, str) else PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": SERVER_INFO,
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name", "")
        arguments = params.get("arguments") or {}
        handler = HANDLERS.get(name)
        if not handler:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name}"},
            }
        try:
            data = handler(arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            sys.stderr.write(f"[dietspremium-ops] tool {name} failed:\n{traceback.format_exc()}\n")
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc), "tool": name}, ensure_ascii=False)}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not supported: {method}"},
    }


def main() -> None:
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError as exc:
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(exc)}})
            continue
        resp = handle_request(msg)
        if resp is not None:
            _send(resp)


if __name__ == "__main__":
    main()
