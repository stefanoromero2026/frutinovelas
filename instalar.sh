#!/bin/bash
# Instala todo lo que necesita la skill, SOLO dentro de esta carpeta (no pide contraseña).
# Funciona en Mac (Terminal) y en Windows (Git Bash, el que usa Claude Code). Se puede correr otra vez sin problema.
set -eo pipefail
cd "$(dirname "$0")"
trap 'echo ""; echo "❌ No terminó de instalar. Revisa tu internet y corre ./instalar.sh otra vez: sigue donde se quedó."' ERR
H="$PWD/.herramientas"; mkdir -p "$H" videos
PY="$H/py/bin/python"; UV="$H/uv"; BASE=https://github.com/astral-sh/uv/releases/latest/download
baja() { curl -fsSL --retry 4 --retry-delay 2 -o "$1" "$2"; }

echo "1/3 Preparando Python..."
case "$(uname -s)" in
  MINGW*|MSYS*|CYGWIN*)
    PY="$H/py/Scripts/python.exe"; UV="$H/uv.exe"
    if [ ! -e "$UV" ]; then
      baja "$H/uv.zip" "$BASE/uv-x86_64-pc-windows-msvc.zip"
      powershell -NoProfile -Command "Expand-Archive -Force -LiteralPath '$(cygpath -w "$H/uv.zip")' -DestinationPath '$(cygpath -w "$H")'"
      rm -f "$H/uv.zip"
    fi ;;
  Darwin)
    if [ ! -e "$UV" ]; then
      [ "$(uname -m)" = arm64 ] && A=aarch64 || A=x86_64
      baja "$H/uv.tar.gz" "$BASE/uv-$A-apple-darwin.tar.gz"
      tar xzf "$H/uv.tar.gz" -C "$H" --strip-components 1; rm -f "$H/uv.tar.gz"
    fi ;;
  *) echo "Esta skill funciona en Mac y en Windows."; exit 1 ;;
esac
"$PY" -c "" 2>/dev/null || "$UV" venv -q --clear --python 3.12 "$H/py"

echo "2/3 Instalando el editor de video..."
"$UV" pip install -q --python "$PY" -r motor/requisitos.txt

echo "3/3 Bajando el programa que escucha los diálogos (unos 500 MB, ten paciencia)..."
export HF_HUB_DISABLE_SYMLINKS_WARNING=1 PYTHONUTF8=1 CT2_VERBOSE=-1
"$PY" -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"

chmod +x fruti.sh 2>/dev/null || true
./fruti.sh prueba
echo ""
echo "✅ LISTO: la skill de frutinovelas quedó instalada."
