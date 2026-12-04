#!/usr/bin/env bash
# Start the web interface (default http://127.0.0.1:8776).
# Language: FILM_MCP_LANGUAGE=en (default) or tr, or pass --language tr.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"
exec ./.venv/bin/film-mcp-web "$@"
