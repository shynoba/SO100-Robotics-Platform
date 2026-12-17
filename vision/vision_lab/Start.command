#!/bin/zsh
set -eu
unsetopt BG_NICE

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
  for candidate in python3 python3.13 python3.12 python3.11 python3.10; do
    if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; raise SystemExit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
      TASK_PYTHON="$(command -v "$candidate")"
      break
    fi
  done
  [[ -n "$TASK_PYTHON" ]] || fail "Python 3.10 ou plus récent est nécessaire. Installe Python pour macOS depuis https://www.python.org/downloads/macos/, puis relance ce fichier."
  print -r -- "Préparation de l'environnement local (aucun téléchargement)…"
  "$TASK_PYTHON" -m venv "$TASK_DIR/.venv" || fail "Impossible de créer l'environnement Python local."
  TASK_PYTHON="$TASK_DIR/.venv/bin/python"
fi

print -r -- "Vision Lab : http://127.0.0.1:8765"
print -r -- "Laisse cette fenêtre ouverte. Ctrl+C arrête l'application."
("$TASK_PYTHON" -c 'import time, webbrowser; time.sleep(1.5); webbrowser.open("http://127.0.0.1:8765")') &
exec "$TASK_PYTHON" "$TASK_DIR/server.py" --port 8765 --data-dir "$TASK_DIR/data"
