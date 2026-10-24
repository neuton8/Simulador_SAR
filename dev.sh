#!/usr/bin/env bash
# Start the API (uvicorn --reload) and the web app (next dev) together.
# Ctrl+C, or either server exiting, stops both.
#   ./dev.sh
#   API_PORT=8001 WEB_PORT=3001 ./dev.sh
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-3000}"
export SAR_SIM_CORS_ORIGINS="${SAR_SIM_CORS_ORIGINS:-http://localhost:${WEB_PORT}}"
export NEXT_PUBLIC_API_URL="${NEXT_PUBLIC_API_URL:-http://localhost:${API_PORT}}"

# Scripts do not read ~/.bashrc, so load nvm and select the Node version in web/.nvmrc.
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
if [[ -s "$NVM_DIR/nvm.sh" ]]; then
  set +eu
  # shellcheck source=/dev/null
  source "$NVM_DIR/nvm.sh" --no-use
  nvm use --silent "$(<"$ROOT/web/.nvmrc")" >/dev/null \
    || echo "dev.sh: nvm could not select Node $(<"$ROOT/web/.nvmrc")." >&2
  set -eu
fi

for tool in uv node pnpm; do
  if ! command -v "$tool" >/dev/null; then
    echo "dev.sh: '$tool' not found on PATH." >&2
    exit 1
  fi
done

if [[ ! -d "$ROOT/web/node_modules" ]]; then
  pnpm --dir "$ROOT/web" install --frozen-lockfile
fi

# Job control gives each server its own process group, so cleanup stops the whole tree.
set -m
cleanup() {
  local pgid
  for pgid in $(jobs -p); do
    kill -TERM -- "-$pgid" 2>/dev/null || true
  done
  wait 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM

(cd "$ROOT/api" && PYTHONUNBUFFERED=1 exec uv run uvicorn sar_sim.main:app \
  --reload --reload-dir src --port "$API_PORT") 2>&1 | sed -u 's/^/[api] /' &
(cd "$ROOT/web" && exec pnpm dev --port "$WEB_PORT") 2>&1 | sed -u 's/^/[web] /' &

echo "API http://localhost:${API_PORT}  web http://localhost:${WEB_PORT}/signal  (Ctrl+C stops both)"
status=0
wait -n || status=$?
echo "dev.sh: a server exited (status ${status}); stopping the other." >&2
exit "$status"
