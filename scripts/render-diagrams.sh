#!/usr/bin/env bash
# Regenerate light and dark SVG architecture diagrams from source definitions.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY_BIN="${PYTHON:-}"

if [ -z "$PY_BIN" ]; then
  if command -v python3 >/dev/null 2>&1; then
    PY_BIN="python3"
  elif command -v python >/dev/null 2>&1; then
    PY_BIN="python"
  else
    echo "error: python3 or python is required to render diagrams" >&2
    exit 1
  fi
fi

"$PY_BIN" "$ROOT/scripts/render_diagrams.py"
