#!/usr/bin/env bash
# One-time setup for the ADK agents in this folder.
# Usage: ./setup.sh   (safe to re-run)
set -euo pipefail

cd "$(dirname "$0")"

# 1. Python 3.10+ is required by google-adk.
PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
  echo "Error: $PYTHON not found. Install Python 3.10 or newer." >&2
  exit 1
fi
if ! "$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 10))'; then
  echo "Error: Python 3.10+ required, found $("$PYTHON" --version)." >&2
  exit 1
fi

# 2. Virtual environment.
if [ ! -d .venv ]; then
  echo "Creating virtual environment in .venv ..."
  "$PYTHON" -m venv .venv
else
  echo "Using existing .venv"
fi

# 3. Dependencies.
echo "Installing dependencies ..."
.venv/bin/python -m pip install --quiet --upgrade pip
.venv/bin/python -m pip install --quiet -r requirements.txt

# 4. API key file (the repo-root .env applies to every agent).
ENV_FILE=../.env
if [ ! -f "$ENV_FILE" ]; then
  cp ../.env.example "$ENV_FILE"
  echo "Created $ENV_FILE from .env.example. Put your GOOGLE_API_KEY in it."
else
  echo "Found existing $ENV_FILE (left unchanged)"
fi

# 5. Node.js is needed by agents that start MCP servers with npx.
if ! command -v npx >/dev/null 2>&1; then
  echo "Warning: npx not found. Install Node.js to use geography_assistant_mcp."
fi

echo
echo "Setup complete. To run the agents:"
echo "  cd adk-workspace && source .venv/bin/activate && adk web"
