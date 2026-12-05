#!/usr/bin/env bash
# ==============================================================================
# /var/www/html/OpenMausBot/dietspremium/stop.sh
# Gracefully stops the DietsPremium OpenMausBot server.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
PID_FILE="${ROOT_DIR}/.runtime/openmausbot.pid"
CF_PID_FILE="${ROOT_DIR}/.runtime/cloudflared.pid"

if [ -f "${CF_PID_FILE}" ]; then
    CF_PID="$(cat "${CF_PID_FILE}" 2>/dev/null || true)"
    if [ -n "${CF_PID}" ] && kill -0 "${CF_PID}" 2>/dev/null; then
        echo "🛑 Stopping Cloudflare HTTPS tunnel (PID ${CF_PID})..."
        kill -TERM "${CF_PID}" 2>/dev/null || true
    fi
    rm -f "${CF_PID_FILE}"
fi

if [ ! -f "${PID_FILE}" ]; then
    echo "ℹ️  OpenMausBot is not running (no PID file)."
    exit 0
fi

PID="$(cat "${PID_FILE}" 2>/dev/null || true)"
if [ -n "${PID}" ] && kill -0 "${PID}" 2>/dev/null; then
    echo "🛑 Stopping OpenMausBot (PID ${PID})..."
    kill -TERM "${PID}" 2>/dev/null || true
    for _ in $(seq 1 15); do
        if ! kill -0 "${PID}" 2>/dev/null; then
            break
        fi
        sleep 1
    done
    if kill -0 "${PID}" 2>/dev/null; then
        echo "⚠️  Force stopping OpenMausBot (PID ${PID})..."
        kill -KILL "${PID}" 2>/dev/null || true
    fi
    echo "✅ OpenMausBot stopped."
else
    echo "ℹ️  Stale PID file removed (process ${PID:-unknown} not running)."
fi

rm -f "${PID_FILE}"
