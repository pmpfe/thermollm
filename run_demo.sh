#!/usr/bin/env bash
# Procedimento simplificado para correr ou gerar «Conquistar o tempo» (v8)
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

# Reutiliza venv existente (repositório completo ou pacote portátil)
if [ -x "$DIR/.venv/bin/python" ]; then
    VENV_DIR="$DIR/.venv"
elif [ -x "$DIR/build/perf/.venv/bin/python" ]; then
    VENV_DIR="$DIR/build/perf/.venv"
else
    VENV_DIR="$DIR/.venv"
    echo "[1/2] A criar ambiente Python em $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    echo "[2/2] A instalar dependências (build/v8/requirements.txt)..."
    "$VENV_DIR/bin/pip" install --upgrade pip -q
    "$VENV_DIR/bin/pip" install -r "$DIR/build/v8/requirements.txt"
fi

if ! "$VENV_DIR/bin/python" -c "import skia, numpy, PIL, glfw, sounddevice" 2>/dev/null; then
    echo "A instalar dependências em falta..."
    "$VENV_DIR/bin/pip" install -r "$DIR/build/v8/requirements.txt"
fi

if [ "$#" -eq 0 ]; then
    exec "$VENV_DIR/bin/python" -u "$DIR/build/v8/demo_v8.py" --play
else
    exec "$VENV_DIR/bin/python" -u "$DIR/build/v8/demo_v8.py" "$@"
fi
