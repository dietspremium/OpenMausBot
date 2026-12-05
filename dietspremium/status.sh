#!/usr/bin/env bash
# ==============================================================================
# /var/www/html/OpenMausBot/dietspremium/status.sh
# Shows live status of OpenMausBot, MCP servers, engines, bots, and DietsPremium
# companion services (OpenViking, MiroFish GPU, DietsPremium DEV).
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

if [ -f "${SCRIPT_DIR}/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    source "${SCRIPT_DIR}/.env"
    set +a
fi

OMB_PORT="${OMB_PORT:-8799}"
OMB_DATA_DIR="${OMB_DATA_DIR:-${ROOT_DIR}/.runtime/data}"
MIROFISH_LLM_BASE="${MIROFISH_LLM_BASE:-http://192.168.1.243:18082/v1}"
PID_FILE="${ROOT_DIR}/.runtime/openmausbot.pid"

echo "=================================================================="
echo "🐭 DietsPremium OpenMausBot Command Center — Status"
echo "=================================================================="

if [ -f "${PID_FILE}" ] && kill -0 "$(cat "${PID_FILE}" 2>/dev/null || echo 0)" 2>/dev/null; then
    echo "Process:          RUNNING (PID $(cat "${PID_FILE}"))"
else
    echo "Process:          STOPPED"
fi

if HEALTH="$(curl -sf "http://127.0.0.1:${OMB_PORT}/api/health" 2>/dev/null)"; then
    echo "Server Health:    OK — ${HEALTH}"
    echo "Web / PWA URL:    http://127.0.0.1:${OMB_PORT}"
    echo ""
    echo "--- Bots & Teams ---"
    OMB_DATA_DIR="${OMB_DATA_DIR}" node --experimental-strip-types "${ROOT_DIR}/server/openmausbot.ts" status --port "${OMB_PORT}" 2>/dev/null || true
    echo ""
    echo "--- MCP Servers (config.json) ---"
    python3 - "${OMB_DATA_DIR}" <<'PY'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]) / "config.json"
if p.is_file():
    d = json.loads(p.read_text())
    for k, v in sorted(d.get("mcpServers", {}).items()):
        enabled = v.get("enabled")
        cmd = v.get("command")
        print(f"  - {k:20s} enabled={enabled} cmd={cmd}")
PY
else
    echo "Server Health:    UNREACHABLE on http://127.0.0.1:${OMB_PORT}"
fi

echo ""
echo "--- Connected DietsPremium Ecosystem ---"
printf "  %-28s " "DietsPremium DEV:"
curl -sfk --max-time 2 "https://dietspremium.dev.com/" >/dev/null && echo "UP (https://dietspremium.dev.com)" || echo "DOWN"
printf "  %-28s " "OpenViking (:1933):"
curl -sf --max-time 2 "http://127.0.0.1:1933/health" >/dev/null && echo "UP (http://127.0.0.1:1933)" || echo "DOWN"
printf "  %-28s " "MiroFish GPU (:18082):"
curl -sf --max-time 2 "${MIROFISH_LLM_BASE}/models" >/dev/null && echo "UP (${MIROFISH_LLM_BASE})" || echo "DOWN"
printf "  %-28s " "Antigravity CLI (agy):"
command -v agy >/dev/null 2>&1 && echo "AVAILABLE ($(command -v agy))" || echo "NOT FOUND"
echo "=================================================================="
