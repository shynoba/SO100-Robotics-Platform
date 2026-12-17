#!/usr/bin/env python3
"""Inférence NCNN réelle ; résultats JSON, aucune commande vers les moteurs."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
import urllib.error
import urllib.request

# Une installation est une action distincte, jamais une conséquence du lancement.
os.environ["YOLO_AUTOINSTALL"] = "false"


def locate_model(model=None, data_dir=None):
    base = Path(data_dir or "~/vision-lab-models").expanduser().resolve()
    version = None
    if model:
        root = Path(model).expanduser().resolve()
    else:
        try:
            current = json.loads((base / "current.json").read_text("utf-8"))
            root = (base / current["path"]).resolve()
            if not root.is_relative_to(base):
                raise ValueError("Chemin modèle invalide.")
            version = current["id"]
        except (OSError, KeyError, ValueError, TypeError) as exc:
            raise ValueError("Aucun modèle reçu. Envoie un export NCNN depuis Vision Lab ou utilise --model DOSSIER.") from exc
    if not root.is_dir():
        raise ValueError("Le dossier modèle n'existe pas.")
    candidates = [param.parent for param in root.rglob("model.ncnn.param")
                  if (param.parent / "model.ncnn.bin").is_file()]
    if len(candidates) != 1:
        raise ValueError("Le dossier doit contenir un seul modèle NCNN (model.ncnn.param et model.ncnn.bin).")
    model_dir = candidates[0]
    if not model_dir.name.endswith("_ncnn_model"):
        raise ValueError("Le dossier contenant les poids doit se terminer par _ncnn_model pour Ultralytics.")
    labels = {}
    for label_file in (root / "labels.json", model_dir / "labels.json"):
        if label_file.is_file():
            try:
                labels = json.loads(label_file.read_text("utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError("Le fichier labels.json du modèle est illisible.") from exc
            break
    return model_dir, labels, version or root.name


def detections(result, labels):
    output = []
    mapping = labels.get("yolo_to_class", [])
    classes = {item["id"]: item.get("name", str(item["id"])) for item in labels.get("classes", [])}
    if result.boxes is None:
        return output
    for box in result.boxes:
        yolo_id = int(box.cls.item())
        class_id = mapping[yolo_id] if yolo_id < len(mapping) else yolo_id
        cx, cy, width, height = box.xywhn[0].cpu().tolist()
        left, top = max(0.0, cx - width / 2), max(0.0, cy - height / 2)
        output.append({
            "class_id": class_id,
            "name": classes.get(class_id, result.names.get(yolo_id, str(yolo_id))),
            "confidence": round(float(box.conf.item()), 6),
            "x": round(left, 6), "y": round(top, 6),
            "w": round(min(width, 1 - left), 6), "h": round(min(height, 1 - top), 6),
        })
    return output


def emit_result(result, labels, version, elapsed_ms=None):
    elapsed_ms = elapsed_ms if elapsed_ms is not None else sum((result.speed or {}).values())
    print(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "model_version": version,
        "width": result.orig_shape[1], "height": result.orig_shape[0],
        "elapsed_ms": round(elapsed_ms, 2),
        "inference_ms": round((result.speed or {}).get("inference", 0), 2),
        "boxes": detections(result, labels),
    }, ensure_ascii=False, allow_nan=False), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Tester un modèle NCNN Vision Lab sur le Pi (sortie JSON).")
    parser.add_argument("--model", help="Dossier exporté ; sinon dernier modèle reçu par le compagnon.")
    parser.add_argument("--data-dir", default="~/vision-lab-models")
    parser.add_argument("--source", required=True, help="Image, vidéo, index USB (0), ou companion pour la caméra partagée.")
    parser.add_argument("--companion-url", default="http://127.0.0.1:8766")
    parser.add_argument("--token", default=os.environ.get("VISION_LAB_PI_TOKEN", ""))
    parser.add_argument("--conf", type=float, default=0.35)
    parser.add_argument("--imgsz", type=int, help="Taille de l'export par défaut ; surcharge facultative.")
    parser.add_argument("--interval", type=float, default=0.2, help="Pause entre images en mode companion.")
    parser.add_argument("--frames", type=int, default=0, help="Nombre maximum d'images ; 0 = continuer.")
    args = parser.parse_args()
    if (not 0.01 <= args.conf <= 1 or (args.imgsz is not None and not 32 <= args.imgsz <= 1280)
            or args.frames < 0 or args.interval < 0):
        parser.error("Seuil, taille d'image, intervalle ou nombre d'images invalide.")
    if args.source == "companion" and not args.token:
        parser.error("VISION_LAB_PI_TOKEN est requis pour la caméra du compagnon.")
    try:
        model_dir, labels, version = locate_model(args.model, args.data_dir)
        os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(args.data_dir).expanduser() / "settings"))
        with redirect_stdout(sys.stderr):
            from ultralytics import YOLO
            from ultralytics.utils import LOGGER
            LOGGER.setLevel("ERROR")
            model = YOLO(str(model_dir), task="detect")
        image_size = args.imgsz
        if image_size is None:
            metadata_file = model_dir / "metadata.yaml"
            if metadata_file.is_file():
                import yaml
                metadata = yaml.safe_load(metadata_file.read_text("utf-8")) or {}
                image_size = metadata.get("imgsz", 640)
            else:
                image_size = 640
        if args.source == "companion":
            import cv2
            import numpy as np
            count = 0
            while not args.frames or count < args.frames:
                start = time.perf_counter()
                request = urllib.request.Request(args.companion_url.rstrip("/") + "/frame.jpg",
                                                 headers={"Authorization": "Bearer " + args.token})
                with urllib.request.urlopen(request, timeout=15) as response:
                    raw = response.read(15 * 1024 * 1024 + 1)
                if len(raw) > 15 * 1024 * 1024:
                    raise ValueError("Image caméra trop volumineuse.")
                frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
                if frame is None:
                    raise ValueError("Image caméra invalide.")
                with redirect_stdout(sys.stderr):
                    results = model.predict(source=frame, conf=args.conf, imgsz=image_size,
                                            device="cpu", verbose=False)
                for result in results:
                    emit_result(result, labels, version, (time.perf_counter() - start) * 1000)
                count += 1
                if not args.frames or count < args.frames:
                    time.sleep(args.interval)
        else:
            source = int(args.source) if args.source.isdigit() else args.source
            with redirect_stdout(sys.stderr):
                results = model.predict(source=source, conf=args.conf, imgsz=image_size,
                                        device="cpu", stream=True, verbose=False)
            try:
                count = 0
                while True:
                    with redirect_stdout(sys.stderr):
                        result = next(results, None)
                    if result is None:
                        break
                    count += 1
                    emit_result(result, labels, version)
                    if args.frames and count >= args.frames:
                        break
            finally:
                results.close()
    except KeyboardInterrupt:
        return 0
    except ImportError:
        print("Inférence indisponible : installe ultralytics et ncnn dans l'environnement Python du Pi (voir README).", file=sys.stderr)
        return 1
    except urllib.error.HTTPError as exc:
        print(f"La caméra du compagnon refuse la demande (HTTP {exc.code}). Vérifie le jeton et le compagnon.", file=sys.stderr)
        return 1
    except Exception as exc:
        print("Inférence arrêtée : " + str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
