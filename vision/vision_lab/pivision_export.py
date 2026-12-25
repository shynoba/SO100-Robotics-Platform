"""Portable, data-only PiVision 8 bundle. Dimensions are (width, height)."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

PROFILES = ((256, 192), (288, 224), (320, 256))
FILES = ("model.ncnn.param", "model.ncnn.bin", "metadata.yaml")


def convert(model, folder: Path) -> Path:
    import yaml
    import ncnn
    import numpy as np

    root = folder / "profiles"
    root.mkdir()
    for width, height in PROFILES:
        source = Path(model.export(format="ncnn", imgsz=[height, width], batch=1,
                                   end2end=False, device="cpu"))
        meta = yaml.safe_load((source / "metadata.yaml").read_text())
        if (meta["task"] != "detect" or meta.get("end2end") or meta["batch"] != 1
                or meta["imgsz"] != [height, width]):
            raise ValueError(f"Export NCNN incompatible à {width} px.")
        # Check actual tensor dimensions on the Mac before sharing.
        net = ncnn.Net()
        if net.load_param(str(source / FILES[0])) or net.load_model(str(source / FILES[1])):
            raise ValueError("Chargement NCNN impossible.")
        inp, = net.input_names()
        out, = net.output_names()
        anchors = sum((width // s) * (height // s) for s in (8, 16, 32))
        if not any("anchor_points" in line and f"0={anchors}" in line.split()
                   for line in (source / FILES[0]).read_text().splitlines()):
            raise ValueError("Grille NCNN incompatible avec PiVision.")
        with net.create_extractor() as ex:
            frame = np.zeros((3, height, width), dtype=np.float32)
            if ex.input(inp, ncnn.Mat(frame)):
                raise ValueError("Entrée NCNN refusée.")
            status, tensor = ex.extract(out)
            if status or np.asarray(tensor).shape != (4 + len(meta["names"]), anchors):
                raise ValueError("Sortie NCNN incompatible avec PiVision.")
        dest = root / str(width)
        dest.mkdir()
        for filename in FILES[:2]:
            (source / filename).replace(dest / filename)
        # Exclude Ultralytics' description containing the training machine's path.
        clean = {k: meta[k] for k in ("task", "batch", "imgsz", "names", "version", "license")}
        clean["end2end"] = False
        (dest / FILES[2]).write_text(yaml.safe_dump(clean, allow_unicode=True))
    return root


def package(source: Path, dest: Path, version: str) -> None:
    import yaml

    hashes = {}
    names = None
    with ZipFile(dest, "w", ZIP_DEFLATED) as archive:
        for width, height in PROFILES:
            folder = source / str(width)
            meta = yaml.safe_load((folder / "metadata.yaml").read_text())
            if names is None:
                names = meta["names"]
            if meta["names"] != names or meta["imgsz"] != [height, width]:
                raise ValueError("Profils NCNN incohérents.")
            for filename in FILES:
                path = folder / filename
                if path.is_symlink() or not path.resolve().is_relative_to(source):
                    raise ValueError("Chemin NCNN invalide.")
                data = path.read_bytes()
                key = f"{width}/{filename}"
                hashes[key] = hashlib.sha256(data).hexdigest()
                archive.writestr(key, data)
        archive.writestr("pivision.json", json.dumps({
            "schema": 1, "model": "yolo26n", "dataset_version": version,
            "names": names, "sha256": hashes
        }, ensure_ascii=False))
