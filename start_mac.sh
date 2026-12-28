#!/bin/bash
# Set up and run SHARP natively on an Apple Silicon Mac (no Docker).
set -euo pipefail
cd "$(dirname "$0")"

if [[ "$(uname -s)" != Darwin || "$(uname -m)" != arm64 ]]; then
    echo "This launcher requires an Apple Silicon Mac. Use start.sh for NVIDIA hosts." >&2
    exit 1
fi

missing=()
command -v uv >/dev/null || missing+=(uv)
{ command -v ffmpeg && command -v ffprobe; } >/dev/null || missing+=(ffmpeg)
if (( ${#missing[@]} )); then
    echo "Install the missing tools first: brew install ${missing[*]}" >&2
    exit 1
fi

# Reinstall only when the dependency list changes.
stamp=.venv/.sharp-installed
if [[ ! -f $stamp || pyproject.toml -nt $stamp ]]; then
    [[ -x .venv/bin/python ]] || uv venv --python 3.13 .venv
    uv pip install --python .venv/bin/python -e ".[web]"
    touch "$stamp"
fi

# Only this Mac can connect by default. Set HOST=0.0.0.0 to allow LAN devices.
export HOST="${HOST:-127.0.0.1}"
export PORT="${PORT:-8080}"
if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $PORT is in use. Choose another one, such as: PORT=8090 ./start_mac.sh" >&2
    exit 1
fi

scheme=http
[[ -n "${SHARP_TLS_CERT:-}" ]] && scheme=https
echo "SHARP: $scheme://localhost:$PORT  (the first prediction downloads the 2.6 GB model if needed)"
exec .venv/bin/python app.py
