#!/usr/bin/env bash
# ==============================================================================
# /var/www/html/OpenMausBot/dietspremium/start.sh
#
# Starts the native DietsPremium OpenMausBot Command Center server (default :8799),
# ensures the Web/PWA UI is built, wires DietsPremium MCP servers (MiroFish 13
# cohorts + Vision, OpenViking, Graphify, Antigravity CLI, DietsPremium MCP v2),
# applies dietspremium/team.yaml, and optionally enables phone pairing (--lan /
# --tailscale / --public-url).
#
# Usage:
#   ./start.sh                    # Local loopback (http://127.0.0.1:8799)
#   ./start.sh --lan              # Local + LAN access & phone pairing QR
#   ./start.sh --tailscale        # Tailscale HTTPS + phone pairing QR
#   ./start.sh --public-url URL   # Behind existing HTTPS proxy + phone QR
#   ./start.sh --foreground       # Run attached to terminal
#   ./start.sh --no-team          # Skip applying dietspremium/team.yaml
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Ensure NVM Node, pnpm, OpenCode, and Antigravity CLI are always on PATH (crucial for GNOME .desktop launch)
for _p in "${HOME}/.nvm/versions/node/"*/bin "${HOME}/.local/share/pnpm" "${HOME}/.opencode/bin" "${HOME}/.local/bin" "/usr/local/bin"; do
    [ -d "${_p}" ] && PATH="${_p}:${PATH}"
done
export PATH

if [ -f "${SCRIPT_DIR}/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    source "${SCRIPT_DIR}/.env"
    set +a
fi

export OMB_PORT="${OMB_PORT:-8799}"
export OMB_WEBHOOK_PORT="${OMB_WEBHOOK_PORT:-8800}"
export OMB_DATA_DIR="${OMB_DATA_DIR:-${ROOT_DIR}/.runtime/data}"
export OMB_SERVER_NAME="${OMB_SERVER_NAME:-DietsPremium HQ}"
export OMB_ANTIGRAVITY_NATIVE_CLI="${OMB_ANTIGRAVITY_NATIVE_CLI:-1}"
export DIETSPREMIUM_ROOT="${DIETSPREMIUM_ROOT:-/home/code33/Projects/dietspremium/html}"
export OPENVIKING_DIR="${OPENVIKING_DIR:-/var/www/html/openviking}"
export MIROLAB_DIR="${MIROLAB_DIR:-/var/www/html/mirolab}"
export MIROFISH_DIR="${MIROFISH_DIR:-${MIROLAB_DIR}}"
export MIROFISH_LLM_BASE="${MIROFISH_LLM_BASE:-http://192.168.1.243:18082/v1}"

ACCESS_MODE="${OMB_ACCESS_MODE:-local}"
PUBLIC_URL="${OMB_PUBLIC_URL:-}"
FOREGROUND=0
APPLY_TEAM=1

while [ $# -gt 0 ]; do
    case "$1" in
        --lan) ACCESS_MODE="lan" ;;
        --tailscale) ACCESS_MODE="tailscale" ;;
        --public-url)
            ACCESS_MODE="public-url"
            shift
            PUBLIC_URL="${1:-}"
            ;;
        --foreground|-f) FOREGROUND=1 ;;
        --no-team) APPLY_TEAM=0 ;;
        --help|-h)
            sed -n '2,18p' "$0"
            exit 0
            ;;
        *)
            echo "Unknown option: $1" >&2
            exit 2
            ;;
    esac
    shift
done

RUNTIME_DIR="${ROOT_DIR}/.runtime"
LOG_DIR="${RUNTIME_DIR}/logs"
PID_FILE="${RUNTIME_DIR}/openmausbot.pid"
LOG_FILE="${LOG_DIR}/server.log"
mkdir -p "${LOG_DIR}" "${OMB_DATA_DIR}"

if [ ! -d "${ROOT_DIR}/node_modules" ]; then
    echo "📦 Installing Node dependencies (pnpm install)..."
    (cd "${ROOT_DIR}" && pnpm install --frozen-lockfile || pnpm install)
fi

if [ ! -f "${ROOT_DIR}/dist/index.html" ]; then
    echo "🏗️  Building OpenMausBot Web/PWA UI (vite build)..."
    (cd "${ROOT_DIR}" && pnpm exec vite build)
fi

# Ensure isolated dietspremium-mcp stdio bridge runtime exists inside .runtime/
DP_MCP_TGZ="${DIETSPREMIUM_ROOT}/dietspremium-mcp/dietspremium-mcp-0.0.21.tgz"
DP_MCP_BIN="${RUNTIME_DIR}/dietspremium-mcp/node_modules/dietspremium-mcp/bin/mcp.js"
if [ -f "${DP_MCP_TGZ}" ] && [ ! -f "${DP_MCP_BIN}" ]; then
    echo "🔌 Installing isolated dietspremium-mcp bridge inside .runtime/..."
    mkdir -p "${RUNTIME_DIR}/dietspremium-mcp"
    [ -f "${RUNTIME_DIR}/dietspremium-mcp/package.json" ] || echo '{"name":"dp-mcp-runtime","private":true}' > "${RUNTIME_DIR}/dietspremium-mcp/package.json"
    (cd "${RUNTIME_DIR}/dietspremium-mcp" && pnpm add "${DP_MCP_TGZ}" >/dev/null 2>&1 || true)
fi

# Bootstrap config.json idempotently (MCP servers, GPU provider, PL language, draft-only rules)
python3 "${SCRIPT_DIR}/bootstrap_config.py"

# Build serve arguments
SERVE_ARGS=(
    "--experimental-strip-types"
    "${ROOT_DIR}/server/openmausbot.ts"
    "serve"
    "--port" "${OMB_PORT}"
    "--data-dir" "${OMB_DATA_DIR}"
    "--label" "${OMB_SERVER_NAME}"
)

case "${ACCESS_MODE}" in
    lan)
        SERVE_ARGS+=("--lan")
        ;;
    tailscale)
        SERVE_ARGS+=("--tailscale")
        ;;
    public-url)
        if [ -z "${PUBLIC_URL}" ]; then
            echo "❌ --public-url requires an https:// URL" >&2
            exit 2
        fi
        SERVE_ARGS+=("--public-url" "${PUBLIC_URL}")
        ;;
    *)
        SERVE_ARGS+=("--no-pair")
        ;;
esac

if [ -f "${PID_FILE}" ]; then
    OLD_PID="$(cat "${PID_FILE}" 2>/dev/null || true)"
    if [ -n "${OLD_PID}" ] && kill -0 "${OLD_PID}" 2>/dev/null; then
        echo "ℹ️  OpenMausBot is already running (PID ${OLD_PID}) on http://127.0.0.1:${OMB_PORT}"
        if [ "${APPLY_TEAM}" -eq 1 ]; then
            "${SCRIPT_DIR}/apply-team.sh" || true
        fi
        exit 0
    fi
    rm -f "${PID_FILE}"
fi

echo "=================================================================="
echo "🐭 Starting DietsPremium OpenMausBot Command Center"
echo "   Web / PWA URL:   http://127.0.0.1:${OMB_PORT}"
echo "   Webhook Port:    127.0.0.1:${OMB_WEBHOOK_PORT}"
echo "   Access Mode:     ${ACCESS_MODE}"
echo "   Data Dir:        ${OMB_DATA_DIR}"
echo "   MiroFish GPU:    ${MIROFISH_LLM_BASE}"
echo "   Publish Policy:  DRAFT ONLY (hard-disabled)"
echo "=================================================================="

if [ "${FOREGROUND}" -eq 1 ]; then
    exec node "${SERVE_ARGS[@]}"
fi

if command -v setsid >/dev/null 2>&1; then
    setsid node "${SERVE_ARGS[@]}" </dev/null >"${LOG_FILE}" 2>&1 &
else
    nohup node "${SERVE_ARGS[@]}" </dev/null >"${LOG_FILE}" 2>&1 &
fi
NEW_PID=$!
echo "${NEW_PID}" > "${PID_FILE}"

READY=0
for _ in $(seq 1 30); do
    if curl -sf "http://127.0.0.1:${OMB_PORT}/api/health" >/dev/null 2>&1; then
        READY=1
        break
    fi
    if ! kill -0 "${NEW_PID}" 2>/dev/null; then
        echo "❌ OpenMausBot exited during startup. Last log lines:" >&2
        tail -n 40 "${LOG_FILE}" >&2 || true
        rm -f "${PID_FILE}"
        exit 1
    fi
    sleep 1
done

if [ "${READY}" -ne 1 ]; then
    echo "❌ Timed out waiting for http://127.0.0.1:${OMB_PORT}/api/health" >&2
    tail -n 40 "${LOG_FILE}" >&2 || true
    exit 1
fi

echo "✅ OpenMausBot server healthy (PID ${NEW_PID})"

if [ "${APPLY_TEAM}" -eq 1 ]; then
    "${SCRIPT_DIR}/apply-team.sh" || echo "⚠️  Team apply returned non-zero; run ./dietspremium/apply-team.sh manually."
fi

if [ "${ACCESS_MODE}" != "local" ]; then
    echo ""
    echo "📱 Pairing block (from server log):"
    grep -A 18 "Pairing code" "${LOG_FILE}" 2>/dev/null || echo "   Run ./dietspremium/pair.sh to print a fresh phone/desktop QR code."
fi

echo ""
echo "🚀 Open in browser:  http://127.0.0.1:${OMB_PORT}"
if [ "${OMB_SKIP_DEFAULT_PAIR:-0}" != "1" ]; then
    echo "🔑 Browser sign-in link (one-time, valid 10 min):"
    "${SCRIPT_DIR}/pair.sh" 2>/dev/null || echo "   Run ${SCRIPT_DIR}/pair.sh to print a fresh sign-in link."
fi
echo "📋 Logs:             ${LOG_FILE}"
echo "🩺 Status:           ${ROOT_DIR}/status.sh"
echo "📱 New pairing code: ${SCRIPT_DIR}/pair.sh"
