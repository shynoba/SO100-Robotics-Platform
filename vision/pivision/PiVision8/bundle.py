"""Load a trusted collaborator's PiVision export into the session directory."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

PROFILES = {"256": 192, "288": 224, "320": 256}
LIMITS = {"model.ncnn.bin": 32 << 20, "model.ncnn.param": 1 << 20, "metadata.yaml": 65536}


def load_bundle(path, folder):
    import yaml

    files = {f"{width}/{name}": limit for width in PROFILES for name, limit in LIMITS.items()}
    models = {}
    with ZipFile(path) as archive:
        limits = {**files, "pivision.json": 65536}
        if (len(archive.infolist()) != len(limits) or set(archive.namelist()) != set(limits)
                or any(not 0 < item.file_size <= limits[item.filename] for item in archive.infolist())):
            raise ValueError("Contenu du ZIP PiVision 8 invalide.")
        manifest = json.loads(archive.read("pivision.json"))
        if (manifest["schema"] != 1 or manifest["model"] != "yolo26n"
                or set(manifest["sha256"]) != set(files)):
            raise ValueError("Manifeste PiVision 8 incompatible.")
        for width, height in PROFILES.items():
            root = Path(folder) / width
            root.mkdir()
            for filename in LIMITS:
                key = f"{width}/{filename}"
                data = archive.read(key)
                if hashlib.sha256(data).hexdigest() != manifest["sha256"][key]:
                    raise ValueError(f"Empreinte invalide pour {key}")
                (root / filename).write_bytes(data)
            meta = yaml.safe_load((root / "metadata.yaml").read_text())
            if (meta["imgsz"] != [height, int(width)] or meta["task"] != "detect"
                    or meta["batch"] != 1 or meta["end2end"] is not False
                    or {str(k): v for k, v in meta["names"].items()} != manifest["names"]):
                raise ValueError(f"Métadonnées incompatibles pour {width}")
            models[width] = root
    return models
