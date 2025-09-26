#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$(pwd):${PYTHONPATH:-}"
uvicorn api.app:app --reload --host 0.0.0.0 --port 8000
