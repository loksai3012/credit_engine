#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
make install
make demo
echo "Setup complete. For real models, run make data, make validate-data, make features, and make train."
