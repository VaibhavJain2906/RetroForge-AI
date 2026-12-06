#!/usr/bin/env bash
set -euo pipefail

# Portable startup script for RetroForge AI (handles repository paths containing spaces)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND_DIR="$REPO_ROOT/backend"
FRONTEND_DIR="$REPO_ROOT/frontend"

if [ -x "$BACKEND_DIR/.venv_mac/bin/python" ]; then
  PY_BIN="$BACKEND_DIR/.venv_mac/bin/python"
elif [ -x "$BACKEND_DIR/.venv/bin/python" ]; then
  PY_BIN="$BACKEND_DIR/.venv/bin/python"
else
  PY_BIN="python3"
fi

echo "Starting RetroForge AI backend from: $BACKEND_DIR"
"$PY_BIN" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --app-dir "$BACKEND_DIR" &
BACKEND_PID=$!

echo "Starting RetroForge AI frontend from: $FRONTEND_DIR"
npm --prefix "$FRONTEND_DIR" run dev &
FRONTEND_PID=$!

trap 'kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true' EXIT INT TERM
wait
