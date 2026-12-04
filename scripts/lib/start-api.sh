#!/usr/bin/env bash

ensure_aurel_api() {
  local lock_dir="$ROOT/backend/.aurel-api-start.lock"
  local backend_pid=""
  local readiness=""
  local _ attempt

  if ! curl --silent --fail http://127.0.0.1:8000/api/v1/health/live >/dev/null; then
    if curl --silent http://127.0.0.1:8000/ >/dev/null; then
      echo "Port 8000 is occupied by a service that is not AUREL; stop it or configure the port." >&2
      return 1
    fi
    if ! mkdir "$lock_dir" 2>/dev/null; then
      for _ in {1..30}; do
        if curl --silent --fail http://127.0.0.1:8000/api/v1/health/live >/dev/null; then break; fi
        sleep 1
      done
    else
      trap 'rmdir "$lock_dir" 2>/dev/null || true' EXIT
      if ! curl --silent --fail http://127.0.0.1:8000/api/v1/health/live >/dev/null; then
        if [[ "$AUREL_MODE" == "demo" && ( ! -f backend/artifacts/demo/application_only/bundle.joblib || ! -f backend/artifacts/demo/full_history/bundle.joblib ) ]]; then
          "$PYTHON" -m aurel.modeling.demo
        fi
        nohup env PYTHONPATH=backend/src AUREL_MODE="$AUREL_MODE" "$PYTHON" -m uvicorn aurel.api:app --host 127.0.0.1 --port 8000 \
          >backend/aurel-api.log 2>&1 < /dev/null &
        backend_pid=$!
        printf '%s\n' "$backend_pid" > backend/.aurel-api.pid
        echo "Started shared AUREL API (PID $backend_pid) at http://127.0.0.1:8000"
        for _ in {1..30}; do
          if curl --silent --fail http://127.0.0.1:8000/api/v1/health/live >/dev/null; then break; fi
          sleep 1
        done
        if ! curl --silent --fail http://127.0.0.1:8000/api/v1/health/live >/dev/null; then
          echo "AUREL API failed to start. Inspect backend/aurel-api.log; setup: make install" >&2
          kill "$backend_pid" 2>/dev/null || true
          rm -f backend/.aurel-api.pid
          return 1
        fi
      fi
      rmdir "$lock_dir" 2>/dev/null || true
      trap - EXIT
    fi
  else
    echo "Reusing healthy AUREL API at http://127.0.0.1:8000"
  fi

  readiness="$(curl --silent http://127.0.0.1:8000/api/v1/health/ready || true)"
  if ! printf '%s' "$readiness" | "$PYTHON" -c \
    'import json,sys; r=json.load(sys.stdin); sys.exit(0 if r.get("status")=="ready" and r.get("data_mode")==sys.argv[1] else 1)' \
    "$AUREL_MODE"; then
    echo "AUREL API is not ready in $AUREL_MODE mode: ${readiness:-no response}" >&2
    if [[ "$AUREL_MODE" == "real" ]]; then
      echo "Train and verify both real bundles before launch: make data && make validate-data && make features && make train" >&2
    else
      echo "Create the labelled demo models with: make demo" >&2
    fi
    return 1
  fi
}
