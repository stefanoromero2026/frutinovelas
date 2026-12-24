#!/bin/bash
# Uso: ./fruti.sh prompts|revisar|escuchar|hoja|armar|sincronia|prueba ...   (Mac o Windows con Git Bash)
D="$(cd "$(dirname "$0")" && pwd)"; H="$D/.herramientas"; export PYTHONUTF8=1 CT2_VERBOSE=-1
PY="$H/py/bin/python"; [ -e "$H/py/Scripts/python.exe" ] && PY="$H/py/Scripts/python.exe"
[ -e "$PY" ] || { echo "Falta instalar: corre ./instalar.sh"; exit 1; }
[ -e "$D/motor/$1.py" ] || { echo "Uso: ./fruti.sh prompts|revisar|escuchar|hoja|armar|sincronia|prueba"; exit 2; }
exec "$PY" "$D/motor/$1.py" "${@:2}"
