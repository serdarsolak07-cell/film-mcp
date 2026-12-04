#!/usr/bin/env bash
# film mcp install: create a virtualenv, install dependencies, and prepare the MCP commands.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Language: FILM_MCP_LANGUAGE, LANGUAGE, or LANG. Default: en
_lang_raw="${FILM_MCP_LANGUAGE:-${LANGUAGE:-${LANG:-}}}"
_lang="$(printf '%s' "$_lang_raw" | tr '[:upper:]' '[:lower:]' | cut -d: -f1 | cut -d. -f1 | cut -d_ -f1 | cut -d- -f1)"
if [ "$_lang" = "tr" ]; then
  msg() {
    case "$1" in
      creating) echo "==> .venv oluşturuluyor" ;;
      deps) echo "==> Bağımlılıklar kuruluyor" ;;
      done) echo; echo "Kurulum tamam."; echo "  MCP sunucusu (stdio) : $DIR/.venv/bin/film-mcp"; echo "  Web arayüzü          : $DIR/.venv/bin/film-mcp-web"; echo; echo "Web arayüzünü açmak için: ./start-web.sh"; echo "Dil: FILM_MCP_LANGUAGE=tr ./start-web.sh  (veya en)" ;;
    esac
  }
else
  msg() {
    case "$1" in
      creating) echo "==> Creating .venv" ;;
      deps) echo "==> Installing dependencies" ;;
      done) echo; echo "Install finished."; echo "  MCP server (stdio) : $DIR/.venv/bin/film-mcp"; echo "  Web interface      : $DIR/.venv/bin/film-mcp-web"; echo; echo "To open the web interface: ./start-web.sh"; echo "Language: FILM_MCP_LANGUAGE=tr ./start-web.sh  (or en)" ;;
    esac
  }
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"

echo "==> Python: $($PYTHON_BIN --version)"
if [ ! -d .venv ]; then
  msg creating
  "$PYTHON_BIN" -m venv .venv
fi

msg deps
./.venv/bin/pip install --quiet --upgrade pip
./.venv/bin/pip install --quiet -e .
./.venv/bin/pip install --quiet pytest

msg done
