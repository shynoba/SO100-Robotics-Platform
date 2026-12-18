#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo 'Exécutez setup.command pour créer l’environnement Python.' >&2
  exit 1
fi
runner=.venv/bin/python
if [[ "$(uname -s)" == Darwin ]]; then
  runner=.venv/bin/mjpython
fi
exec "$runner" -m so100_sim.main --rosbridge "${SO100_ROSBRIDGE_URL:-ws://127.0.0.1:9090}" "$@"
