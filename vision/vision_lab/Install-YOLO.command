#!/bin/zsh
set -eu

TASK_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
cd "$TASK_DIR"

fail() {
  print -r -- "$1"
  read -r "reply?Appuie sur Entrée pour fermer. "
  exit 1
}

TASK_PYTHON=""
if [[ -x "$TASK_DIR/.venv/bin/python" ]]; then
  TASK_PYTHON="$TASK_DIR/.venv/bin/python"
else
  for candidate in python3.13 python3 python3.12 python3.11 python3.10; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
      TASK_PYTHON="$(command -v "$candidate")"
      break
    fi
  done
  [[ -n "$TASK_PYTHON" ]] || fail "Python 3.10 ou plus récent est nécessaire. Installe-le depuis https://www.python.org/downloads/macos/."
  "$TASK_PYTHON" -m venv "$TASK_DIR/.venv" || fail "Impossible de créer l'environnement Python local."
  TASK_PYTHON="$TASK_DIR/.venv/bin/python"
fi

print -r -- "Installation du moteur YOLO sur ce Mac."
print -r -- "Cette étape télécharge Ultralytics, PyTorch, Pillow et les convertisseurs NCNN / ONNX. Elle peut prendre plusieurs minutes."
"$TASK_PYTHON" -m pip install --upgrade pip || fail "Impossible de préparer l'installation. Vérifie la connexion Internet."
"$TASK_PYTHON" -m pip install -r "$TASK_DIR/requirements-tested.txt" || fail "Installation incomplète. Les messages ci-dessus indiquent la cause."
print -r -- "Installation terminée. Arrête Vision Lab avec Ctrl+C puis relance Start.command."
read -r "reply?Appuie sur Entrée pour fermer. "
