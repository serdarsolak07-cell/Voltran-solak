#!/usr/bin/env bash
# MCP istemcileri bu dosyayı çalıştırır. config.json buradan ortama yazılır,
# böylece paneldeki ayarlar bir sonraki oturumda sunucuya geçer.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
NODE="$ROOT/.tools/node/bin/node"
if [[ ! -x "$NODE" ]]; then
  NODE="$(command -v node || true)"
fi
if [[ -z "$NODE" ]]; then
  echo "local-skills-mcp: node bulunamadı. ./install.sh çalıştırın." >&2
  exit 1
fi
if [[ ! -f "$ROOT/dist/index.js" ]]; then
  echo "local-skills-mcp: dist/index.js yok. ./install.sh çalıştırın." >&2
  exit 1
fi

EXPORTS="$("$NODE" "$ROOT/web/lib.mjs" --print-env)"
if [[ -n "$EXPORTS" ]]; then
  # shellcheck disable=SC1090
  eval "$EXPORTS"
fi

exec "$NODE" "$ROOT/dist/index.js" "$@"
