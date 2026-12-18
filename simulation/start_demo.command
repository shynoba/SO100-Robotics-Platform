#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then echo 'Exécutez setup.command d’abord.'; exit 1; fi
mkdir -p recordings
runner=.venv/bin/python
if [[ "$(uname -s)" == Darwin ]]; then runner=.venv/bin/mjpython; fi
exec "$runner" -m so100_sim.main --demo --csv "recordings/demo_$(date +%Y%m%d_%H%M%S).csv" "$@"
