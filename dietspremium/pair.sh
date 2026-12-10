#!/usr/bin/env bash
# ==============================================================================
# /var/www/html/OpenMausBot/dietspremium/pair.sh
# Prints a one-time pairing code + QR link for phone (PWA/iOS/Android) or desktop.
# Usage:
#   ./dietspremium/pair.sh                 # Full pairing code
#   ./dietspremium/pair.sh --phone         # Phone chat+approvals pairing code
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

for _p in "${HOME}/.nvm/versions/node/"*/bin "${HOME}/.local/share/pnpm" "${HOME}/.local/bin" "/usr/local/bin"; do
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
export OMB_DATA_DIR="${OMB_DATA_DIR:-${ROOT_DIR}/.runtime/data}"

exec node --experimental-strip-types "${ROOT_DIR}/server/openmausbot.ts" pair --port "${OMB_PORT}" --data-dir "${OMB_DATA_DIR}" "$@"
