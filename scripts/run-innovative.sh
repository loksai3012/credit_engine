#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH=backend/src
PYTHON="${PYTHON:-python3}"
source scripts/lib/start-api.sh
FRONTEND_PID=""

if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
  echo "Node.js and npm are required. Install Node.js 20+ and run: make install" >&2
  exit 1
fi
if ! "$PYTHON" -c 'import fastapi, duckdb, sklearn, pandas' >/dev/null 2>&1; then
  echo "Backend dependencies are missing. Run: make install" >&2
  exit 1
fi
if [[ ! -d frontend/node_modules ]]; then
  echo "Frontend dependencies are missing. Run: make install" >&2
  exit 1
fi
if [[ -f .env ]]; then
  AUREL_MODE="${AUREL_MODE:-$("$PYTHON" -c 'from dotenv import dotenv_values; print(dotenv_values(".env").get("AUREL_MODE") or "demo")')}"
else
  AUREL_MODE="${AUREL_MODE:-demo}"
fi
export AUREL_MODE
if [[ "$AUREL_MODE" != "demo" && "$AUREL_MODE" != "real" ]]; then
  echo "AUREL_MODE must be demo or real." >&2
  exit 1
fi
ensure_aurel_api
if curl --silent --fail http://127.0.0.1:5173/ >/dev/null; then
  echo "Port 5173 is already serving a frontend. Stop it before launching another Innovative UI." >&2
  exit 1
fi
echo "Innovative UI: http://127.0.0.1:5173"
echo "Ctrl+C stops this frontend. A shared API is left running for the other design; stop its PID explicitly when finished."
npm --prefix frontend run dev:innovative
