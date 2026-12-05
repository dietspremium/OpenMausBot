#!/usr/bin/env bash
# ==============================================================================
# /var/www/html/OpenMausBot/dietspremium/apply-team.sh
# Idempotently applies dietspremium/team.yaml to the running OpenMausBot server.
# Optional: pass `--set-model antigravity/<model-id>` to switch all HQ bots to a
# specific Google Gemini (Antigravity) model once signed in.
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

export OMB_PORT="${OMB_PORT:-8799}"
export OMB_DATA_DIR="${OMB_DATA_DIR:-${ROOT_DIR}/.runtime/data}"

if [ "${1:-}" = "--set-model" ] && [ -n "${2:-}" ]; then
    MODEL_SPEC="$2"
    echo "🧠 Switching DietsPremium HQ bots to model: ${MODEL_SPEC}"
    for BOT in "DietsPremium Strateg" "Radar Konkurencji" "Panel MiroFish" "Studio Kampanii" "Mostek Antigravity"; do
        node --experimental-strip-types "${ROOT_DIR}/server/openmausbot.ts" set-model --port "${OMB_PORT}" "${BOT}" "${MODEL_SPEC}" || true
    done
    exit 0
fi

echo "👥 Applying DietsPremium HQ team (dietspremium/team.yaml)..."
node --experimental-strip-types "${ROOT_DIR}/server/openmausbot.ts" team apply --port "${OMB_PORT}" "${SCRIPT_DIR}/team.yaml" "$@"
