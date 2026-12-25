#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
v5="${PIVISION5_DIR:-../PiVision5}"
url=http://127.0.0.1:18778
model=""
if [[ -n "${2:-}" ]]; then
  model="$2"
  [[ "$model" == /* ]] || model="$OLDPWD/$model"
  [[ -f "$model" && -r "$model" ]] || { echo "ZIP introuvable : $model"; exit 2; }
fi
if curl --noproxy '*' -fsS --max-time 1 "$url/status" 2>/dev/null | grep -q '"v": 8'; then
  echo "Session déjà ouverte. Arrêter le lanceur précédent avant de choisir un modèle."
  exit 1
fi
for f in fast_ncnn.py rectangle.py essais.py profils.py liaison.py exemple.jpg; do
  [[ -f "$v5/$f" ]] || { echo "Fichier V5 manquant : $v5/$f"; exit 1; }
done
host="${1:-${PIVISION_HOST:-}}"
[[ -n "$host" ]] || { echo "Usage: bash Live.command utilisateur@hote [modele.zip] (ou PIVISION_HOST)"; exit 2; }
[[ "$host" =~ ^[a-zA-Z0-9_][a-zA-Z0-9_.-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*$ ]] || exit 2
sock=$(mktemp -d /tmp/vision8.XXXXXXXX)
opts=(-o StrictHostKeyChecking=yes -o ConnectTimeout=8 -o ControlMaster=auto -o ControlPersist=90 -o "ControlPath=$sock/ssh")
cleanup(){
  if [[ -n "${remote:-}" && "$remote" =~ ^/home/[a-zA-Z0-9_.-]+/vision-v8\.[a-zA-Z0-9]+$ ]]; then
    ssh "${opts[@]}" -o BatchMode=yes "$host" "rm -f -- '$remote/pivision.zip'" || echo "ZIP à retirer du dossier $remote"
  fi
  if [[ -n "${opener:-}" ]]; then kill "$opener" 2>/dev/null || true; fi; ssh -S "$sock/ssh" -O exit "$host" >/dev/null 2>&1 || true; rmdir "$sock" 2>/dev/null || true; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for port in 18775 18776 18777; do
 if curl --noproxy '*' -fsS --max-time 1 "http://127.0.0.1:$port/status" >/dev/null 2>&1; then echo "Ancien test détecté sur $port : arrêter son lanceur avant les mesures."; fi
done
remote=$(ssh "${opts[@]}" "$host" 'umask 077; mktemp -d "$HOME/vision-v8.XXXXXXXX"')
[[ "$remote" =~ ^/home/[a-zA-Z0-9_.-]+/vision-v8\.[a-zA-Z0-9]+$ ]] || exit 2
scp "${opts[@]}" "$v5/fast_ncnn.py" "$v5/rectangle.py" "$v5/essais.py" "$v5/profils.py" "$v5/liaison.py" "$v5/exemple.jpg" direct.py bundle.py pi.sh index.html live.js style.css "$host:$remote/"
if [[ -n "$model" ]]; then
  scp "${opts[@]}" "$model" "$host:$remote/pivision.zip"
fi
( for ((i=0;i<180;i++)); do if curl --noproxy '*' -fsS --max-time 1 "$url/status" 2>/dev/null | grep -q '"v": 8'; then open "$url"; exit 0; fi; sleep 1; done ) & opener=$!
echo "PiVision8 • $url • garder ce terminal ouvert. Ctrl+C pour quitter."
echo "Si sudo demande un mot de passe, saisir celui du Raspberry Pi. L’interface s’ouvrira lorsque le serveur répondra."
ssh -t "${opts[@]}" -o ExitOnForwardFailure=yes -L 127.0.0.1:18778:127.0.0.1:8778 "$host" "bash '$remote/pi.sh'"
