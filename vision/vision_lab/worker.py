#!/usr/bin/env python3
"""Isolated, real Ultralytics jobs. No simulated results or eager ML imports."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path


def write_json(path: Path, value: object) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    temporary.replace(path)


def choose_device(value: str) -> str:
    if value != "auto":
        return value
    import torch
    return "mps" if torch.backends.mps.is_available() else "cpu"


def run(config: dict, job_dir: Path) -> dict:
    # Importing torch / Ultralytics and model execution never block the web server.
    from ultralytics import YOLO
    mode = config["mode"]
    if mode == "train":
        model = YOLO(config["model"])
        model.train(
            data=str(job_dir / "dataset" / "data.yaml"),
            epochs=config["epochs"], imgsz=config["imgsz"],
            batch=config["batch"], device=choose_device(config["device"]),
            project=str(job_dir / "run"), name="train", exist_ok=True,
            seed=42, deterministic=True, save=True, cache=False, workers=0,
            plots=False, verbose=True,
        )
        best = job_dir / "run" / "train" / "weights" / "best.pt"
        if not best.is_file():
            raise RuntimeError("L'entraînement n'a pas produit best.pt.")
        return {"ok": True, "model_path": str(best)}
    if mode == "export":
        model = YOLO(config["model_path"])
        if config["format"] == "pivision8":
            from pivision_export import convert
            return {"ok": True, "export_path": str(convert(model, job_dir))}
        exported = model.export(format=config["format"], imgsz=config["imgsz"], device="cpu")
        path = Path(exported).resolve()
        if not path.exists():
            raise RuntimeError("La conversion n'a produit aucun fichier.")
        return {"ok": True, "export_path": str(path)}
    if mode == "predict":
        started = time.perf_counter()
        model = YOLO(config["model_path"])
        results = model.predict(source=config["image_path"], conf=config["conf"],
                                device=choose_device(config["device"]), verbose=False)
        boxes = []
        classes = config["classes"]
        class_map = config["yolo_to_class"]
        by_id = {item["id"]: item for item in classes}
        for result in results:
            if result.boxes is None:
                continue
            for coords, class_idx, confidence in zip(result.boxes.xyxyn.tolist(),
                                                     result.boxes.cls.tolist(),
                                                     result.boxes.conf.tolist()):
                idx = int(class_idx)
                if idx < 0 or idx >= len(class_map):
                    raise RuntimeError("La sortie du modèle ne correspond pas à ses classes sauvegardées.")
                class_id = class_map[idx]
                x1, y1, x2, y2 = [min(1.0, max(0.0, float(v))) for v in coords]
                boxes.append({"class_id": class_id, "name": by_id[class_id]["name"],
                              "x": x1, "y": y1, "w": x2-x1, "h": y2-y1,
                              "confidence": float(confidence)})
        return {"ok": True, "boxes": boxes,
                "elapsed_ms": round((time.perf_counter()-started)*1000, 1)}
    raise ValueError("Mode de travail inconnu.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    args = parser.parse_args()
    config_path = Path(args.config).resolve()
    job_dir = config_path.parent
    result_path = job_dir / "worker-result.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
        # Ultralytics stores configuration inside the application data directory.
        os.environ.setdefault("YOLO_CONFIG_DIR", str(job_dir / "settings"))
        os.environ["YOLO_AUTOINSTALL"] = "false"
        result = run(config, job_dir)
        write_json(result_path, result)
        return 0
    except Exception as exc:
        traceback.print_exc()
        write_json(result_path, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})
        return 1


if __name__ == "__main__":
    sys.exit(main())
