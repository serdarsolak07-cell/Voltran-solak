#!/usr/bin/env bash
# local-skills-mcp taşınabilir kurulum.
# Başka bir bilgisayarda: ./install.sh
# Node 22 yoksa resmi ikiliyi .tools/node içine indirir. sudo istemez.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

OK='\033[0;32m'; BILGI='\033[0;36m'; UYARI='\033[1;33m'; HATA='\033[0;31m'; SIFIR='\033[0m'
bilgi() { echo -e "${BILGI}→  $*${SIFIR}"; }
tamam() { echo -e "${OK}✓ $*${SIFIR}"; }
uyar() { echo -e "${UYARI}!  $*${SIFIR}"; }
hata() { echo -e "${HATA}✗ $*${SIFIR}"; }

echo "════════════════════════════════════════════════════════"
echo "  local-skills-mcp — otomatik kurulum"
echo "  Dizin: $ROOT"
echo "════════════════════════════════════════════════════════"

node_major() {
  "$1" -p "Number(process.versions.node.split('.')[0])"
}

install_portable_node() {
  local arch version url tmp
  case "$(uname -m)" in
    x86_64) arch="linux-x64" ;;
    aarch64|arm64) arch="linux-arm64" ;;
    *) hata "Desteklenmeyen mimari: $(uname -m)"; exit 1 ;;
  esac
  if ! command -v curl >/dev/null 2>&1 || ! command -v tar >/dev/null 2>&1; then
    hata "curl ve tar gerekli"
    exit 1
  fi
  bilgi "Node 22 indiriliyor (sudo yok, .tools/node)"
  version="$(curl -fsSL https://nodejs.org/dist/index.json | python3 -c "import json,sys; print(next(r['version'] for r in json.load(sys.stdin) if r['version'].startswith('v22.')))")"
  url="https://nodejs.org/dist/${version}/node-${version}-${arch}.tar.xz"
  tmp="$(mktemp -d)"
  curl -fL --retry 3 -o "$tmp/node.tar.xz" "$url"
  tar -xJf "$tmp/node.tar.xz" -C "$tmp"
  rm -rf "$ROOT/.tools/node"
  mkdir -p "$ROOT/.tools"
  mv "$tmp/node-${version}-${arch}" "$ROOT/.tools/node"
  rm -rf "$tmp"
  tamam "Node $($ROOT/.tools/node/bin/node --version) .tools/node içinde"
}

bilgi "[1/5] Node"
NODE=""
if command -v node >/dev/null 2>&1 && [[ "$(node_major node)" -ge 22 ]]; then
  NODE="$(command -v node)"
  tamam "Sistem Node $($NODE --version) ($NODE)"
else
  if [[ -x "$ROOT/.tools/node/bin/node" ]] && [[ "$(node_major "$ROOT/.tools/node/bin/node")" -ge 22 ]]; then
    NODE="$ROOT/.tools/node/bin/node"
    tamam "Taşınabilir Node $($NODE --version)"
  else
    install_portable_node
    NODE="$ROOT/.tools/node/bin/node"
  fi
fi
NPM="$(dirname "$NODE")/npm"
if [[ ! -x "$NPM" ]]; then
  NPM="$(command -v npm || true)"
fi
if [[ -z "$NPM" ]]; then
  hata "npm bulunamadı"
  exit 1
fi

bilgi "[2/5] Bağımlılıklar"
if [[ -f package-lock.json ]]; then
  "$NPM" ci
else
  "$NPM" install
fi
tamam "bağımlılıklar kuruldu"

bilgi "[3/5] Derleme ve beceri kontrolü"
"$NODE" "$ROOT/scripts/normalize-skills.mjs"
"$NPM" run build
tamam "dist/index.js hazır"

bilgi "[4/5] Ayar ve istemci kaydı"
if [[ ! -f "$ROOT/config.json" ]]; then
  cp "$ROOT/config.example.json" "$ROOT/config.json"
  tamam "config.json yazıldı"
else
  tamam "mevcut config.json korundu"
fi
"$NODE" "$ROOT/web/lib.mjs" --ensure-token >/dev/null
tamam "HTTP token hazır (config.json → server.token)"
chmod +x "$ROOT/install.sh" "$ROOT/baslat.sh" "$ROOT/durdur.sh" "$ROOT/scripts/mcp.sh"
"$NODE" "$ROOT/web/lib.mjs" --register
tamam "MCP kaydı güncellendi (Cursor, Claude Code, OpenCode; kurulu olanlar)"

DESKTOP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$DESKTOP_DIR"
cat >"$DESKTOP_DIR/local-skills-mcp.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Yerel Beceriler
Comment=Local Skills MCP paneli
Exec=$ROOT/baslat.sh
Terminal=false
Categories=Development;
StartupNotify=true
EOF
chmod +x "$DESKTOP_DIR/local-skills-mcp.desktop" || true
tamam "uygulama menüsü kaydı: Yerel Beceriler"

bilgi "[5/5] Panel"
URL="$("$ROOT/baslat.sh" --no-browser)"
tamam "panel hazır"

echo
echo "────────────────────────────────────────────────────────"
echo "  Kurulum bitti."
echo "  Panel    : $URL"
echo "  Başlat   : ./baslat.sh"
echo "  Durdur   : ./durdur.sh"
echo "  MCP      : $ROOT/scripts/mcp.sh"
echo "  Yenile   : ./install.sh"
echo "────────────────────────────────────────────────────────"
