#!/usr/bin/env bash
# Prepara (ou atualiza) o projeto de vídeos. Pode rodar de novo: só refaz o que falta.
#   instalar.sh [PASTA]     padrão: ~/cifra-video
#   instalar.sh --onde      mostra a pasta já instalada (sai com 1 se não houver ou estiver incompleta)
# Não usa sudo e não mexe em nada fora da PASTA, do registro abaixo e dos caches de download.
set -euo pipefail
PLUGIN="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REG="${XDG_CONFIG_HOME:-$HOME/.config}/cifra-video/pasta"
VER="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$PLUGIN/.claude-plugin/plugin.json" | head -1)"

if [ "${1:-}" = "--onde" ]; then
  [ -f "$REG" ] || { echo "não instalado"; exit 1; }
  d="$(cat "$REG")"
  [ -f "$d/.instalado" ] || { echo "instalação incompleta em $d"; exit 1; }
  [ "$(cat "$d/.instalado")" = "$VER" ] || { echo "versão antiga em $d (plugin $VER): rode instalar.sh de novo"; exit 1; }
  echo "$d"; exit 0
fi

WS="${1:-$( [ -f "$REG" ] && cat "$REG" || echo "$HOME/cifra-video")}"
passo() { printf '\n▸ %s\n' "$*"; }
morre() { echo "ERRO: $*" >&2; exit 1; }
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64) NODE_P=darwin-arm64 ;; Darwin-x86_64) NODE_P=darwin-x64 ;;
  Linux-x86_64) NODE_P=linux-x64 ;; Linux-aarch64) NODE_P=linux-arm64 ;;
  *) morre "sistema não suportado: $(uname -sm). No Windows, use o WSL." ;;
esac
command -v curl >/dev/null || morre "falta o curl"
if [ -e "$WS" ] && [ ! -f "$WS/.cifra-video" ] && [ -n "$(ls -A "$WS" 2>/dev/null)" ]; then morre "$WS já existe e não é deste plugin. Escolha outra pasta."; fi
mkdir -p "$WS"; WS="$(cd "$WS" && pwd)"
[ "$(df -Pk "$WS" | awk 'NR==2{print int($4/1048576)}')" -ge 4 ] || morre "menos de 4 GB livres em $WS"
mkdir -p "$WS/.tools/bin"; touch "$WS/.cifra-video"; rm -f "$WS/.instalado"
mkdir -p "$(dirname "$REG")"; printf '%s' "$WS" > "$REG"

passo "projeto em $WS"
if [ -d "$WS/pipeline" ] && ! { diff -rq -x __pycache__ "$PLUGIN/motor/pipeline" "$WS/pipeline" && diff -rq "$PLUGIN/motor/src" "$WS/src"; } >/dev/null 2>&1; then
  old="$WS/.anterior/$(date +%Y%m%d-%H%M%S)"; mkdir -p "$old"; cp -R "$WS/pipeline" "$WS/src" "$old/"; echo "código anterior guardado em $old"
fi
for f in src pipeline; do rm -rf "${WS:?}/$f"; cp -R "$PLUGIN/motor/$f" "$WS/$f"; done
for f in package.json package-lock.json tsconfig.json requirements.txt cv README.md .gitignore .env.example; do cp "$PLUGIN/motor/$f" "$WS/$f"; done
chmod +x "$WS/cv"
# o que é seu nunca é sobrescrito
for f in brand.json providers.json; do [ -f "$WS/$f" ] || cp "$PLUGIN/motor/$f" "$WS/$f"; done
mkdir -p "$WS"/{acervo,cifras,solos,trabalho,out,public/songs}
cp -R "$PLUGIN/motor/public/fonts" "$WS/public/"
for f in cifras solos; do for x in "$PLUGIN/motor/$f"/*; do [ -f "$WS/$f/$(basename "$x")" ] || cp "$x" "$WS/$f/"; done; done
cd "$WS"; export PATH="$WS/.tools/bin:$PATH"

# rede ruim: tenta de novo e continua o arquivo de onde parou
baixa() { local i; for i in 1 2 3 4 5; do curl -fL --progress-bar --connect-timeout 30 --speed-limit 1000 --speed-time 60 -C - "$1" -o "$2" && return 0; echo "rede falhou, tentativa $i de 5"; sleep $((i * 3)); done; return 1; }
export UV_HTTP_TIMEOUT=300 npm_config_fetch_retries=5 npm_config_fetch_timeout=600000

ok_node() { command -v node >/dev/null && command -v npm >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ]; }
if ! ok_node; then
  passo "Node.js (local, em .tools)"
  t="$WS/.tools/download"; mkdir -p "$t"; base=https://nodejs.org/dist/latest-v22.x
  curl -fsSL --retry 5 "$base/SHASUMS256.txt" -o "$t/sums"
  n="$(awk -v p="-$NODE_P.tar.gz" 'index($2,p){print $2}' "$t/sums")"; [ -n "$n" ] || morre "não achei o Node para $NODE_P"
  soma() { (cd "$t" && grep " $n\$" sums | if command -v sha256sum >/dev/null; then sha256sum -c -; else shasum -a 256 -c -; fi) >/dev/null 2>&1; }
  soma || baixa "$base/$n" "$t/$n" || morre "não consegui baixar o Node; rode de novo para continuar"
  soma || { rm -f "$t/$n"; morre "o arquivo do Node veio corrompido; rode de novo"; }
  rm -rf .tools/node; mkdir -p .tools/node; tar -xzf "$t/$n" -C .tools/node --strip-components 1; rm -rf "$t"
  for b in node npm npx; do ln -sf ../node/bin/$b .tools/bin/$b; done
  ok_node || morre "o Node não funcionou"
fi
echo "node $(node -v)"

if ! command -v uv >/dev/null; then
  passo "uv (gerencia o Python; local, em .tools)"
  curl -fsSL --retry 5 https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$WS/.tools/bin" sh
fi
passo "Python 3.12 e bibliotecas de áudio"
[ -x .venv/bin/python ] && .venv/bin/python -c 'import sys;sys.exit(sys.version_info[:2]!=(3,12))' 2>/dev/null || uv venv -q --clear --python 3.12 .venv
uv pip install -q --python .venv/bin/python -r requirements.txt
uv pip install -q --python .venv/bin/python -U "yt-dlp[default]"

if ! { command -v ffmpeg && command -v ffprobe; } >/dev/null; then
  passo "ffmpeg (local, em .tools)"
  uv pip install -q --python .venv/bin/python static-ffmpeg
  .venv/bin/python - <<'PY'
import os
from static_ffmpeg import run
for src, name in zip(run.get_or_fetch_platform_executables_else_raise(), ("ffmpeg", "ffprobe")):
    dst = f".tools/bin/{name}"
    if os.path.lexists(dst): os.remove(dst)
    os.symlink(src, dst)
PY
fi
ffmpeg -version | head -1

passo "Remotion e navegador de renderização"
npm ci --no-audit --no-fund --loglevel=error
npx remotion browser ensure
if [ "$(uname -s)" = Linux ]; then
  c="$(find node_modules/.remotion -name 'chrome-headless-shell' -type f 2>/dev/null | head -1)"
  if [ -n "$c" ] && ldd "$c" | grep -q 'not found'; then
    echo "FALTAM bibliotecas do sistema para o navegador. Rode com permissão de administrador:"
    echo "  sudo apt-get install -y libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libgbm1 libasound2 libxrandr2 libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libpango-1.0-0 libcairo2 libcups2"
    exit 1
  fi
fi

passo "modelo de transcrição (cerca de 460 MB, só na primeira vez)"
.venv/bin/python -c 'from faster_whisper import WhisperModel; WhisperModel("small", compute_type="int8")' 2>/dev/null || morre "não consegui baixar o modelo Whisper"

passo "teste de ponta a ponta"
./cv testar
./cv song "Exemplo" --source violao --slug exemplo --refresh --no-render
./cv quadros exemplo 1 4
printf '%s' "$VER" > .instalado
printf '\nPRONTO: %s\n' "$WS"
