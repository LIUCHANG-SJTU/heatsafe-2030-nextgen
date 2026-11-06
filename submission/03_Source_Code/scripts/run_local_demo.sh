#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_PORT="${HEATSAFE_BACKEND_PORT:-8000}"
FRONTEND_PORT="${HEATSAFE_FRONTEND_PORT:-5173}"
API_TARGET="${VITE_DEV_API_PROXY_TARGET:-http://127.0.0.1:${BACKEND_PORT}}"

port_in_use() {
  if command -v ss >/dev/null 2>&1 && ss -H -ltn "sport = :${BACKEND_PORT}" 2>/dev/null | grep -q .; then
    return 0
  fi
  if command -v lsof >/dev/null 2>&1 && lsof -nP -iTCP:"${BACKEND_PORT}" -sTCP:LISTEN 2>/dev/null | tail -n +2 | grep -q .; then
    return 0
  fi
  return 1
}

if port_in_use; then
  echo "PORT_${BACKEND_PORT}_OCCUPIED"
  echo "Refusing to start a second backend; stop the known project process or set HEATSAFE_BACKEND_PORT explicitly."
  exit 2
fi

if [[ ! -x "${ROOT_DIR}/.venv/bin/uvicorn" ]]; then
  echo "Missing ${ROOT_DIR}/.venv/bin/uvicorn" >&2
  exit 1
fi

backend_pid=""
frontend_pid=""
cleanup() {
  [[ -n "${frontend_pid}" ]] && kill "${frontend_pid}" 2>/dev/null || true
  [[ -n "${backend_pid}" ]] && kill "${backend_pid}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

(
  cd "${ROOT_DIR}/backend"
  exec "${ROOT_DIR}/.venv/bin/uvicorn" app.main:app --reload --host 127.0.0.1 --port "${BACKEND_PORT}"
) &
backend_pid=$!

(
  cd "${ROOT_DIR}/frontend"
  VITE_DEV_API_PROXY_TARGET="${API_TARGET}" npm run dev -- --host 127.0.0.1 --port "${FRONTEND_PORT}"
) &
frontend_pid=$!

echo "Backend: http://127.0.0.1:${BACKEND_PORT}"
echo "Frontend: http://127.0.0.1:${FRONTEND_PORT}"
echo "Proxy target: ${API_TARGET}"
wait "${backend_pid}" "${frontend_pid}"
