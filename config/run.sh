#!/usr/bin/env bash
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

export PYTHONPATH="$ROOT"

python3 -m uvicorn Core.api:app --host 0.0.0.0 --port 8000 --reload
