#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if docker inspect --type container robo-vision >/dev/null 2>&1; then engine=(docker); else
  echo "Authentification sudo nécessaire pour Docker."
  sudo -v
  engine=(sudo -n docker)
fi
inspect_vision() { "${engine[@]}" inspect --type container --format "$1" robo-vision; }
image=$(inspect_vision '{{.Image}}')
data=$(inspect_vision '{{range .Mounts}}{{if eq .Destination "/data"}}{{.Source}}{{end}}{{end}}')
[[ -n "$data" && "$image" == sha256:* ]] || { echo 'Volume /data ou image introuvable.'; exit 1; }
echo "Démarrage du moteur PiVision8 sur le port 8778…"
exec "${engine[@]}" run --rm -it --pull=never --memory=2g --cpus=4 --user "$(id -u):$(id -g)" \
  --cap-drop=ALL --security-opt=no-new-privileges -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
  -e PYTHONUNBUFFERED=1 -e OPENBLAS_NUM_THREADS=1 -e OMP_NUM_THREADS=4 -e VISION_OUT=/tmp \
  -v "$data:/data:ro" -v "$PWD:/kit:ro" -w /tmp -p 127.0.0.1:8778:8778 --entrypoint python "$image" /kit/direct.py
