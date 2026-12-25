#!/usr/bin/env python3
"""Vision Lab: a local annotation service and isolated, optional YOLO workers.

The standard library is sufficient for annotation. Pillow and Ultralytics are
optional and installed only by the explicit installer shipped with the app.
"""
from __future__ import annotations

import argparse
import base64
import binascii
import copy
import csv
import hashlib
import importlib.util
import io
import ipaddress
import json
import math
import mimetypes
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath

APP_DIR = Path(__file__).resolve().parent
MAX_IMAGE_BYTES = 15 * 1024 * 1024
MAX_ARCHIVE_BYTES = 250 * 1024 * 1024
MAX_RESTORE_BYTES = 500 * 1024 * 1024
SPLITS = ("train", "val", "test")
PALETTE = ("#39b9a7", "#faad5b", "#8b8ff3", "#ef7c9b", "#64aeec", "#a5c56d")
ID_PATTERN = re.compile(r"^[a-f0-9]{32}$")


class APIError(Exception):
    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def strict_json(text: str | bytes):
    def reject_constant(value):
        raise ValueError("Nombre JSON non fini : " + value)
    return json.loads(text, parse_constant=reject_constant)


def atomic_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.flush()
        os.fsync(handle.fileno())
    temp.replace(path)


def string(value: object, label: str, maximum: int = 120, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise APIError(f"{label} doit être du texte.")
    result = value.strip()
    if (not result and not empty) or len(result) > maximum or any(ord(c) < 32 for c in result):
        raise APIError(f"{label} est vide, trop long ou contient des caractères interdits.")
    return result


def number(value: object, label: str, minimum: float, maximum: float, *, integer: bool = False):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise APIError(f"{label} doit être un nombre fini.")
    if not minimum <= value <= maximum or (integer and int(value) != value):
        raise APIError(f"{label} doit être compris entre {minimum:g} et {maximum:g}.")
    return int(value) if integer else float(value)


def valid_split(value: object) -> str:
    if value not in SPLITS:
        raise APIError("Répartition inconnue : choisir train, val ou test.")
    return value


def decoded_data_url(value: object, maximum: int, kind: str = "image") -> tuple[bytes, str]:
    if not isinstance(value, str) or len(value) > (maximum * 4 // 3 + 4096):
        raise APIError("Fichier trop volumineux.", 413)
    match = re.fullmatch(r"data:([^;,]+);base64,([A-Za-z0-9+/=\s]+)", value)
    if not match:
        raise APIError("Fichier attendu au format data URL base64.")
    mime = match[1].lower()
    allowed = ("image/png", "image/jpeg", "image/webp") if kind == "image" else (
        "application/zip", "application/x-zip-compressed", "application/octet-stream")
    if mime not in allowed:
        raise APIError("Format de fichier non pris en charge.")
    try:
        data = base64.b64decode(re.sub(r"\s", "", match[2]), validate=True)
    except (binascii.Error, ValueError):
        raise APIError("Le fichier base64 est invalide.")
    if not data or len(data) > maximum:
        raise APIError("Fichier vide ou trop volumineux.", 413)
    return data, mime


def inspect_image(data: bytes) -> tuple[int, int, str]:
    if len(data) > MAX_IMAGE_BYTES:
        raise APIError("Image trop volumineuse (15 Mo maximum).", 413)
    try:
        from PIL import Image
    except ImportError:
        Image = None
    if Image is not None:
        try:
            with Image.open(io.BytesIO(data)) as img:
                fmt, size = img.format, img.size
                img.verify()
            if fmt not in ("PNG", "JPEG", "WEBP"):
                raise APIError("Utiliser une image PNG, JPEG ou WebP.")
            width, height = size
            ext = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}[fmt]
        except APIError:
            raise
        except Exception:
            raise APIError("L'image est invalide ou endommagée.")
    else:
        try:
            if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 33 and data[12:16] == b"IHDR":
                width, height = struct.unpack(">II", data[16:24])
                if b"IEND" not in data[-16:]:
                    raise ValueError("incomplete PNG")
                ext = "png"
            elif data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"):
                offset = 2
                size = None
                while offset + 4 < len(data):
                    if data[offset] != 255:
                        raise ValueError("JPEG marker")
                    while offset < len(data) and data[offset] == 255:
                        offset += 1
                    marker = data[offset]
                    offset += 1
                    if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                        continue
                    length = struct.unpack(">H", data[offset:offset+2])[0]
                    if length < 2 or offset + length > len(data):
                        raise ValueError("JPEG segment")
                    if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        height, width = struct.unpack(">HH", data[offset+3:offset+7])
                        size = (width, height)
                        break
                    offset += length
                if not size:
                    raise ValueError("JPEG dimensions")
                width, height = size
                ext = "jpg"
            elif data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 30:
                chunk = data[12:16]
                if chunk == b"VP8X":
                    width = 1 + int.from_bytes(data[24:27], "little")
                    height = 1 + int.from_bytes(data[27:30], "little")
                elif chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
                    width, height = [v & 0x3fff for v in struct.unpack("<HH", data[26:30])]
                elif chunk == b"VP8L" and data[20] == 0x2f:
                    bits = int.from_bytes(data[21:25], "little")
                    width, height = (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
                else:
                    raise ValueError("WebP header")
                ext = "webp"
            else:
                raise ValueError("unsupported image")
        except (ValueError, IndexError, struct.error):
            raise APIError("Image PNG, JPEG ou WebP invalide. Installer Pillow pour une validation complète.")
    if width < 1 or height < 1 or width > 15000 or height > 15000 or width * height > 50_000_000:
        raise APIError("Dimensions d'image non prises en charge (50 millions de pixels maximum).")
    return width, height, ext


def embedded_orientation(data: bytes) -> int:
    """Read only the standard EXIF orientation, without an imaging dependency.

    This fallback does not decode or transform pixels. It lets the annotation
    service refuse ambiguous rotated files when Pillow is not installed.
    """
    def tiff_orientation(payload: bytes) -> int:
        if payload.startswith(b"Exif\0\0"):
            payload = payload[6:]
        if len(payload) < 8 or payload[:2] not in (b"II", b"MM"):
            return 1
        order = "little" if payload[:2] == b"II" else "big"
        if int.from_bytes(payload[2:4], order) != 42:
            return 1
        offset = int.from_bytes(payload[4:8], order)
        if offset + 2 > len(payload):
            return 1
        count = int.from_bytes(payload[offset:offset+2], order)
        for index in range(min(count, (len(payload)-offset-2)//12)):
            entry = payload[offset+2+index*12:offset+14+index*12]
            tag = int.from_bytes(entry[:2], order)
            kind = int.from_bytes(entry[2:4], order)
            length = int.from_bytes(entry[4:8], order)
            if tag == 274 and kind == 3 and length == 1:
                value = int.from_bytes(entry[8:10], order)
                return value if 1 <= value <= 8 else 1
        return 1

    if data.startswith(b"\xff\xd8"):
        offset = 2
        while offset+4 <= len(data) and data[offset] == 255:
            while offset < len(data) and data[offset] == 255:
                offset += 1
            if offset >= len(data):
                break
            marker = data[offset]
            offset += 1
            if marker in (0xDA, 0xD9):  # EXIF precedes the compressed pixels.
                break
            if marker in (0x01, 0xD8) or 0xD0 <= marker <= 0xD7:
                continue
            length = int.from_bytes(data[offset:offset+2], "big")
            if length < 2 or offset+length > len(data):
                break
            payload = data[offset+2:offset+length]
            if marker == 0xE1 and payload.startswith(b"Exif\0\0"):
                value = tiff_orientation(payload)
                if value != 1:
                    return value
            offset += length
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        offset = 8
        while offset+12 <= len(data):
            length = int.from_bytes(data[offset:offset+4], "big")
            if offset+12+length > len(data):
                break
            if data[offset+4:offset+8] == b"eXIf":
                return tiff_orientation(data[offset+8:offset+8+length])
            offset += length+12
    elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        offset = 12
        while offset+8 <= len(data):
            length = int.from_bytes(data[offset+4:offset+8], "little")
            if offset+8+length > len(data):
                break
            if data[offset:offset+4] == b"EXIF":
                return tiff_orientation(data[offset+8:offset+8+length])
            offset += 8+length+(length % 2)
    return 1


def canonical_image(data: bytes) -> tuple[bytes, int, int, str]:
    """Make browser annotation and training share the same physical pixels."""
    width, height, ext = inspect_image(data)
    try:
        from PIL import Image, ImageOps
    except ImportError:
        if embedded_orientation(data) != 1:
            raise APIError("Cette photo doit être redressée avant annotation. Lancer Install-YOLO.command pour installer Pillow, ou réexporter la photo sans orientation EXIF.")
        return data, width, height, ext
    try:
        with Image.open(io.BytesIO(data)) as image:
            orientation = image.getexif().get(274, 1)
            if orientation not in (2, 3, 4, 5, 6, 7, 8):
                return data, width, height, ext
            upright = ImageOps.exif_transpose(image)
            output = io.BytesIO()
            options = {}
            if upright.info.get("icc_profile"):
                options["icc_profile"] = upright.info["icc_profile"]
            if upright.info.get("exif"):
                options["exif"] = upright.info["exif"]
            if ext == "jpg":
                options.update(quality=95, subsampling=0)
            elif ext == "webp":
                options["lossless"] = True
            upright.save(output, format={"png":"PNG", "jpg":"JPEG", "webp":"WEBP"}[ext], **options)
        normalized = output.getvalue()
        width, height, ext = inspect_image(normalized)
        return normalized, width, height, ext
    except APIError:
        raise
    except Exception:
        raise APIError("Impossible de redresser cette photo. Réexporter l'image sans métadonnées EXIF.")


def validate_boxes(boxes: object, classes: list[dict]) -> list[dict]:
    if not isinstance(boxes, list) or len(boxes) > 2000:
        raise APIError("La liste de boîtes est invalide (2 000 maximum).")
    ids = {c["id"] for c in classes}
    result = []
    for b in boxes:
        if not isinstance(b, dict) or isinstance(b.get("class_id"), bool) or b.get("class_id") not in ids:
            raise APIError("Une boîte utilise une classe inconnue.")
        x, y = number(b.get("x"), "X", 0, 1), number(b.get("y"), "Y", 0, 1)
        w, h = number(b.get("w"), "Largeur", 0.000001, 1), number(b.get("h"), "Hauteur", 0.000001, 1)
        if x + w > 1.000001 or y + h > 1.000001:
            raise APIError("Une boîte dépasse les limites de l'image.")
        result.append({"class_id": int(b["class_id"]), "x": x, "y": y,
                       "w": min(w, 1-x), "h": min(h, 1-y)})
    return result


def local_address(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if ip.is_loopback:
        return True
    if ip.version == 4:
        return any(ip in ipaddress.ip_network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
    return ip in ipaddress.ip_network("fc00::/7")


def validate_pi_url(value: object) -> str:
    value = string(value, "Adresse du Raspberry", 500, empty=True)
    if not value:
        return ""
    try:
        parsed = urllib.parse.urlsplit(value)
        if parsed.scheme != "http" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError()
        if parsed.path not in ("", "/"):
            raise ValueError()
        port = parsed.port or 80
        if not 1 <= port <= 65535:
            raise ValueError()
        hosts = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
        if not hosts or any(not local_address(item[4][0]) for item in hosts):
            raise ValueError()
    except (ValueError, socket.gaierror):
        raise APIError("Utiliser une adresse HTTP locale du Raspberry, par exemple http://192.168.1.42:8766.")
    return urllib.parse.urlunsplit(("http", parsed.netloc, "", "", ""))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise APIError("Le compagnon Raspberry ne doit pas rediriger les requêtes.", 502)


class Lab:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir.resolve()
        self.lock = threading.RLock()
        self.predict_lock = threading.Lock()
        self.processes: dict[str, subprocess.Popen] = {}
        self.prediction_process: subprocess.Popen | None = None
        self.closing = False
        self.data_dir.mkdir(parents=True, exist_ok=True)
        state_path = self.data_dir / "state.json"
        if state_path.is_file():
            try:
                self.state = strict_json(state_path.read_text(encoding="utf-8"))
                self.validate_state(self.state, self.data_dir)
            except Exception as exc:
                raise RuntimeError(f"Projet illisible : {exc}. Conserver le dossier de données pour récupération.") from exc
        else:
            self.state = {"schema": 1, "next_class_id": 0,
                          "project": {"name": "Mon robot", "classes": [], "pi_url": "", "pi_token": ""},
                          "images": [], "jobs": [], "exports": []}
        for job in self.state["jobs"]:
            if job["status"] in ("queued", "running"):
                job["status"] = "stopped"
                job["error"] = "Le serveur a été arrêté pendant ce travail. Relancer un nouvel entraînement."
        self.save()

    def save(self) -> None:
        atomic_json(self.data_dir / "state.json", self.state)

    @staticmethod
    def validate_state(state: dict, directory: Path) -> None:
        if not isinstance(state, dict) or state.get("schema") != 1:
            raise APIError("Version de sauvegarde inconnue.")
        project = state.get("project")
        if not isinstance(project, dict):
            raise APIError("Projet absent de la sauvegarde.")
        string(project.get("name"), "Nom du projet")
        # Do not resolve a stored host at boot / restoration; it may be offline.
        string(project.get("pi_url", ""), "Adresse du Raspberry", 500, empty=True)
        string(project.get("pi_token", ""), "Jeton du Raspberry", 500, empty=True)
        classes = project.get("classes")
        if not isinstance(classes, list) or len(classes) > 200:
            raise APIError("Classes sauvegardées invalides.")
        ids, names = set(), set()
        for c in classes:
            if not isinstance(c, dict):
                raise APIError("Classe sauvegardée invalide.")
            cid = number(c.get("id"), "ID de classe", 0, 1000000, integer=True)
            cname = string(c.get("name"), "Nom de classe", 60)
            if cid in ids or cname.casefold() in names or not re.fullmatch(r"#[0-9a-fA-F]{6}", c.get("color", "")):
                raise APIError("Classes dupliquées ou couleurs invalides.")
            ids.add(cid)
            names.add(cname.casefold())
        next_id = number(state.get("next_class_id"), "Prochain ID", 0, 1000001, integer=True)
        if ids and next_id <= max(ids):
            raise APIError("Identifiants de classes incohérents.")
        images = state.get("images")
        if not isinstance(images, list) or len(images) > 100000:
            raise APIError("Images sauvegardées invalides.")
        seen = set()
        for img in images:
            if not isinstance(img, dict) or not ID_PATTERN.fullmatch(str(img.get("id", ""))) or img["id"] in seen:
                raise APIError("Identifiant d'image invalide.")
            seen.add(img["id"])
            string(img.get("name"), "Nom d'image", 200)
            string(img.get("group"), "Session", 120)
            valid_split(img.get("split"))
            if not isinstance(img.get("reviewed"), bool):
                raise APIError("Validation d'image invalide.")
            validate_boxes(img.get("boxes"), classes)
            width = number(img.get("width"), "Largeur image", 1, 15000, integer=True)
            height = number(img.get("height"), "Hauteur image", 1, 15000, integer=True)
            relative = img.get("file", "")
            if not isinstance(relative, str) or not re.fullmatch(r"images/" + img["id"] + r"\.(?:png|jpg|webp)", relative):
                raise APIError("Chemin d'image invalide.")
            path = directory / relative
            if not path.is_file() or path.is_symlink():
                raise APIError("Une image de la sauvegarde est manquante.")
            data = path.read_bytes()
            w, h, ext = inspect_image(data)
            if (w, h) != (width, height):
                raise APIError("Dimensions sauvegardées incohérentes.")
            if Path(relative).suffix != "." + ext:
                raise APIError("Format sauvegardé incohérent.")
            img["sha256"] = hashlib.sha256(data).hexdigest()
        if not isinstance(state.get("jobs"), list) or not isinstance(state.get("exports"), list):
            raise APIError("Historique sauvegardé invalide.")
        for job in state["jobs"]:
            if not isinstance(job, dict) or not ID_PATTERN.fullmatch(str(job.get("id", ""))) or job.get("type") not in ("train", "export"):
                raise APIError("Travail sauvegardé invalide.")
            if job.get("status") not in ("queued", "running", "done", "failed", "stopped"):
                raise APIError("Statut de travail invalide.")
            string(job.get("created_at"), "Date du travail", 80)
            number(job.get("epoch"), "Époque", 0, 10000, integer=True)
            number(job.get("epochs"), "Nombre d'époques", 0, 10000, integer=True)
            if not isinstance(job.get("metrics"), list) or not isinstance(job.get("log"), list):
                raise APIError("Journal ou mesures sauvegardés invalides.")
            if len(job["metrics"]) > 10000 or len(job["log"]) > 1000 or any(not isinstance(line, str) or len(line) > 30000 for line in job["log"]):
                raise APIError("Historique sauvegardé trop volumineux.")
            if job["status"] == "done" and job["type"] == "train":
                string(job.get("dataset_version"), "Version du jeu de données", 80)
                manifest = directory / "jobs" / job["id"] / "dataset" / "manifest.json"
                if not manifest.is_file():
                    raise APIError("Les classes d'un modèle sauvegardé sont manquantes.")
                try:
                    snapshot = strict_json(manifest.read_text(encoding="utf-8"))
                    sclasses = snapshot["classes"]
                    mapping = snapshot["yolo_to_class"]
                    if not isinstance(sclasses, list) or not sclasses or mapping != [c["id"] for c in sclasses]:
                        raise ValueError()
                    for c in sclasses:
                        number(c["id"], "ID du modèle", 0, 1000000, integer=True)
                        string(c["name"], "Classe du modèle", 60)
                except (OSError, ValueError, KeyError, TypeError):
                    raise APIError("Les classes sauvegardées du modèle sont invalides.")
        for item in state["exports"]:
            if not isinstance(item, dict) or not ID_PATTERN.fullmatch(str(item.get("id", ""))) or item.get("format") not in ("ncnn", "onnx", "pivision8"):
                raise APIError("Export sauvegardé invalide.")
            if not re.fullmatch(r"exports/[a-f0-9]{32}\.(zip|onnx)", item.get("file", "")):
                raise APIError("Chemin d'export invalide.")
            if not (directory / item["file"]).is_file():
                raise APIError("Un export de la sauvegarde est manquant.")
            string(item.get("name"), "Nom de l'export", 200)
            if item.get("url") != f"/api/exports/{item['id']}/file":
                raise APIError("Lien d'export sauvegardé invalide.")

    def mutate(self, callback):
        with self.lock:
            candidate = copy.deepcopy(self.state)
            result = callback(candidate)
            atomic_json(self.data_dir / "state.json", candidate)
            self.state = candidate
            return result

    def image(self, image_id: str, state: dict | None = None) -> dict:
        for img in (state or self.state)["images"]:
            if img["id"] == image_id:
                return img
        raise APIError("Image introuvable.", 404)

    @staticmethod
    def public_image(img: dict) -> dict:
        result = {k: v for k, v in img.items() if k not in ("file", "sha256")}
        result["url"] = f"/api/images/{img['id']}/file"
        return result

    @staticmethod
    def public_project(project: dict) -> dict:
        return {**{k: v for k, v in project.items() if k != "pi_token"},
                "pi_token_set": bool(project.get("pi_token"))}

    @staticmethod
    def public_job(job: dict) -> dict:
        result = {k: v for k, v in job.items() if not k.startswith("_") and k != "model_url"}
        if job["type"] == "train" and job["status"] == "done":
            result["model_url"] = f"/api/models/{job['id']}/file"
        return result

    def capability(self) -> dict:
        return {"yolo": importlib.util.find_spec("ultralytics") is not None,
                "device": "auto" if sys.platform == "darwin" else "cpu",
                "pillow": importlib.util.find_spec("PIL") is not None}

    def model_job(self) -> dict | None:
        for job in reversed(self.state["jobs"]):
            if job["type"] == "train" and job["status"] == "done" and self.model_path(job["id"]).is_file():
                return job
        return None

    def model_path(self, job_id: str) -> Path:
        if not ID_PATTERN.fullmatch(job_id):
            raise APIError("Identifiant de modèle invalide.", 404)
        return self.data_dir / "jobs" / job_id / "run" / "train" / "weights" / "best.pt"

    def get_state(self) -> dict:
        with self.lock:
            self.refresh_jobs()
            check = self.dataset_check()
            trained = self.model_job()
            return {"project": self.public_project(self.state["project"]),
                    "images": [self.public_image(i) for i in self.state["images"]],
                    "jobs": [self.public_job(j) for j in reversed(self.state["jobs"][-10:])],
                    "capabilities": self.capability(),
                    "model": {"available": bool(trained), **({"job_id": trained["id"],
                        "url": f"/api/models/{trained['id']}/file"} if trained else {})},
                    "exports": [{k: v for k, v in e.items() if k != "file"} for e in self.state["exports"]],
                    "stats": check["counts"]}

    def project_update(self, payload: dict) -> dict:
        updates = {}
        if "name" in payload:
            updates["name"] = string(payload["name"], "Nom du projet")
        if "pi_url" in payload:
            updates["pi_url"] = validate_pi_url(payload["pi_url"])
        if "pi_token" in payload:
            updates["pi_token"] = string(payload["pi_token"], "Jeton du Raspberry", 500, empty=True)
            if not re.fullmatch(r"[\x21-\x7e]*", updates["pi_token"]):
                raise APIError("Le jeton Raspberry doit contenir uniquement des caractères ASCII sans espace.")
        def update(state):
            state["project"].update(updates)
            return self.public_project(state["project"])
        return self.mutate(update)

    def class_update(self, payload: dict, class_id: int | None = None, delete: bool = False) -> dict:
        name = None if delete else string(payload.get("name"), "Nom de classe", 60)
        def update(state):
            classes = state["project"]["classes"]
            existing = next((c for c in classes if c["id"] == class_id), None)
            if class_id is not None and existing is None:
                raise APIError("Classe introuvable.", 404)
            if delete:
                if any(b["class_id"] == class_id for img in state["images"] for b in img["boxes"]):
                    raise APIError("Cette classe est utilisée par des annotations. Corriger les boîtes avant de la supprimer.", 409)
                classes.remove(existing)
                return {"ok": True}
            if any(c["name"].casefold() == name.casefold() and c["id"] != class_id for c in classes):
                raise APIError("Cette classe existe déjà.", 409)
            if existing is not None:
                existing["name"] = name
                return existing
            if len(classes) >= 200:
                raise APIError("200 classes maximum.")
            new = {"id": state["next_class_id"], "name": name,
                   "color": PALETTE[state["next_class_id"] % len(PALETTE)]}
            state["next_class_id"] += 1
            classes.append(new)
            return new
        return self.mutate(update)

    def add_image(self, data: bytes, name: str, group: str, split: str = "train") -> dict:
        data, width, height, ext = canonical_image(data)
        image_id = uuid.uuid4().hex
        entry = {"id": image_id, "name": string(name, "Nom d'image", 200),
                 "width": width, "height": height, "boxes": [], "reviewed": False,
                 "split": valid_split(split), "group": string(group, "Session"),
                 "file": f"images/{image_id}.{ext}", "sha256": hashlib.sha256(data).hexdigest()}
        with self.lock:
            existing = next((img for img in self.state["images"] if img.get("sha256") == entry["sha256"]), None)
            if existing is not None:
                return {**self.public_image(existing), "duplicate": True}
            target = self.data_dir / entry["file"]
            target.parent.mkdir(parents=True, exist_ok=True)
            temp = target.with_suffix(".tmp")
            temp.write_bytes(data)
            temp.replace(target)
            try:
                self.mutate(lambda state: state["images"].append(entry))
            except Exception:
                target.unlink(missing_ok=True)
                raise
        return self.public_image(entry)

    def image_update(self, image_id: str, payload: dict) -> dict:
        def update(state):
            img = self.image(image_id, state)
            if "boxes" in payload:
                img["boxes"] = validate_boxes(payload["boxes"], state["project"]["classes"])
                img["reviewed"] = False
            if "reviewed" in payload:
                if not isinstance(payload["reviewed"], bool):
                    raise APIError("La validation d'image doit être vrai ou faux.")
                img["reviewed"] = payload["reviewed"]
            if "split" in payload:
                img["split"] = valid_split(payload["split"])
            if "group" in payload:
                img["group"] = string(payload["group"], "Session")
            return self.public_image(img)
        return self.mutate(update)

    def image_delete(self, image_id: str) -> dict:
        with self.lock:
            path = self.data_dir / self.image(image_id)["file"]
            self.mutate(lambda state: state["images"].remove(self.image(image_id, state)))
            path.unlink(missing_ok=True)
        return {"ok": True}

    def dataset_version(self, state: dict | None = None) -> str:
        state = state or self.state
        payload = {"classes": state["project"]["classes"],
                   "images": sorted([img for img in state["images"] if img["reviewed"]], key=lambda i: i["id"])}
        return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                         ensure_ascii=False).encode()).hexdigest()[:16]

    def dataset_check(self) -> dict:
        with self.lock:
            classes = copy.deepcopy(self.state["project"]["classes"])
            images = self.state["images"]
            reviewed = [i for i in images if i["reviewed"]]
            counts = {"total": len(images), "reviewed": len(reviewed),
                      **{split: sum(i["split"] == split for i in reviewed) for split in SPLITS}}
            errors, warnings = [], []
            if not classes:
                errors.append("Créer au moins une classe à reconnaître.")
            if counts["train"] < 2:
                errors.append("Valider au moins deux images d'entraînement.")
            if counts["val"] < 1:
                errors.append("Valider au moins une image de validation prise lors d'une autre session.")
            groups = {}
            for img in reviewed:
                groups.setdefault(img["group"], set()).add(img["split"])
            leaking = sorted(group for group, splits in groups.items() if len(splits) > 1)
            if leaking:
                errors.append("Une session est répartie entre plusieurs ensembles : " + ", ".join(leaking[:5]) + ". Regrouper ses images dans un seul ensemble.")
            class_counts = []
            for c in classes:
                row = {"id": c["id"], "name": c["name"],
                       **{split: sum(b["class_id"] == c["id"] for i in reviewed if i["split"] == split for b in i["boxes"]) for split in SPLITS}}
                class_counts.append(row)
                if row["train"] == 0:
                    errors.append(f"La classe « {c['name']} » n'a aucune boîte d'entraînement.")
                elif row["train"] < 10:
                    warnings.append(f"Peu d'exemples pour « {c['name']} » : commencer un essai puis ajouter des situations variées.")
                if row["val"] == 0:
                    warnings.append(f"Aucune boîte de validation pour « {c['name']} » : sa qualité ne pourra pas être évaluée correctement.")
            train_counts = [c["train"] for c in class_counts if c["train"]]
            if train_counts and max(train_counts) > 5 * min(train_counts):
                warnings.append("Les classes sont déséquilibrées : ajouter des exemples des classes les moins présentes.")
            if counts["test"] == 0:
                warnings.append("Aucun ensemble test indépendant : en ajouter avant de choisir un modèle définitif.")
            if len(reviewed) < len(images):
                warnings.append(f"{len(images)-len(reviewed)} image(s) non validée(s) seront exclues.")
            hashes = {}
            for img in reviewed:
                hashes.setdefault(img.get("sha256", img["id"]), set()).add(img["split"])
            if any(len(splits) > 1 for splits in hashes.values()):
                errors.append("Une image identique existe dans plusieurs ensembles. Supprimer le doublon ou le regrouper.")
            return {"ready": not errors, "errors": errors, "warnings": warnings,
                    "counts": counts, "classes": class_counts, "version": self.dataset_version()}

    def split_dataset(self, payload: dict) -> dict:
        validation = number(payload.get("validation", 20), "Part validation", 1, 80, integer=True)
        test = number(payload.get("test", 10), "Part test", 0, 80, integer=True)
        if validation + test >= 100:
            raise APIError("Conserver une part pour l'entraînement.")
        def update(state):
            reviewed = [img for img in state["images"] if img["reviewed"]]
            groups = {}
            for img in reviewed:
                groups.setdefault(img["group"], []).append(img)
            if len(groups) < 3:
                raise APIError("Il faut au moins trois sessions validées distinctes pour une répartition automatique.")
            ordered = sorted(groups, key=lambda group: hashlib.sha256(group.encode()).hexdigest())
            n = len(ordered)
            nval = max(1, round(n * validation / 100))
            ntest = max(1, round(n * test / 100)) if test else 0
            while nval + ntest >= n:
                if ntest > 1:
                    ntest -= 1
                elif nval > 1:
                    nval -= 1
                else:
                    raise APIError("Ces proportions ne laissent aucune session d'entraînement.")
            assignments = {g: ("val" if idx < nval else "test" if idx < nval+ntest else "train") for idx, g in enumerate(ordered)}
            for img in state["images"]:
                if img["group"] in assignments:
                    img["split"] = assignments[img["group"]]
            return {"ok": True, "groups": assignments}
        result = self.mutate(update)
        result["check"] = self.dataset_check()
        return result

    def snapshot_dataset(self, directory: Path) -> dict:
        # Caller holds self.lock, so images and metadata cannot change mid-snapshot.
        check = self.dataset_check()
        if not check["ready"]:
            raise APIError("Jeu de données incomplet : " + " ".join(check["errors"]), 409)
        classes = copy.deepcopy(sorted(self.state["project"]["classes"], key=lambda c: c["id"]))
        yolo_to_class = [c["id"] for c in classes]
        mapping = {cid: idx for idx, cid in enumerate(yolo_to_class)}
        reviewed = [copy.deepcopy(i) for i in self.state["images"] if i["reviewed"]]
        directory.mkdir(parents=True, exist_ok=True)
        for split in SPLITS:
            (directory / "images" / split).mkdir(parents=True, exist_ok=True)
            (directory / "labels" / split).mkdir(parents=True, exist_ok=True)
        for img in reviewed:
            ext = Path(img["file"]).suffix
            shutil.copy2(self.data_dir / img["file"], directory / "images" / img["split"] / (img["id"]+ext))
            lines = [f"{mapping[b['class_id']]} {b['x']+b['w']/2:.8f} {b['y']+b['h']/2:.8f} {b['w']:.8f} {b['h']:.8f}" for b in img["boxes"]]
            (directory / "labels" / img["split"] / (img["id"]+".txt")).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        # Omitting path lets Ultralytics resolve against the YAML's directory.
        # The training snapshot adds an absolute path only for its local worker.
        yaml = "train: images/train\nval: images/val\n"
        if check["counts"]["test"]:
            yaml += "test: images/test\n"
        yaml += "names:\n" + "".join(f"  {idx}: {json.dumps(c['name'], ensure_ascii=False)}\n" for idx, c in enumerate(classes))
        (directory / "data.yaml").write_text(yaml, encoding="utf-8")
        manifest = {"schema": 1, "created_at": now(), "project": self.state["project"]["name"],
                    "version": check["version"], "classes": classes, "yolo_to_class": yolo_to_class,
                    "images": reviewed, "check": check}
        atomic_json(directory / "manifest.json", manifest)
        (directory / "README.txt").write_text(
            "Jeu de données YOLO exporté par Vision Lab. Seules les images validées sont incluses.\n"
            "Une image sans boîte est un exemple négatif (fichier label vide).\n"
            "Les identifiants YOLO sont contigus ; manifest.json conserve les IDs originaux et les sessions.\n"
            "Après extraction, utiliser le chemin de data.yaml pour entraîner YOLO.\n"
            "Ne pas déplacer des vues d'une même session entre entraînement, validation et test.\n", encoding="utf-8")
        return manifest

    def dataset_download(self) -> bytes:
        with self.lock, tempfile.TemporaryDirectory(prefix="dataset-", dir=self.data_dir) as temp:
            folder = Path(temp)
            self.snapshot_dataset(folder)
            return self.zip_folder(folder)

    @staticmethod
    def zip_folder(folder: Path) -> bytes:
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.rglob("*")):
                if path.is_file() and not path.is_symlink():
                    archive.write(path, path.relative_to(folder).as_posix())
        return out.getvalue()

    def backup(self) -> bytes:
        with self.lock:
            self.refresh_jobs()
            if self.has_active_job():
                raise APIError("Attendre la fin du travail ou l'arrêter avant de sauvegarder.", 409)
            files = []
            for path in sorted(self.data_dir.rglob("*")):
                if not path.is_file() or path.is_symlink() or path.name == "state.json" or path.suffix == ".tmp":
                    continue
                relative = path.relative_to(self.data_dir)
                if relative.parts[0] in ("images", "jobs", "exports") and "settings" not in relative.parts:
                    files.append((path, relative))
            if sum(path.stat().st_size for path, _ in files) > MAX_RESTORE_BYTES - 1024 * 1024:
                raise APIError("La sauvegarde complète dépasse 500 Mo. Exporter le jeu de données et le modèle séparément.", 413)
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr("state.json", json.dumps(self.state, ensure_ascii=False, allow_nan=False))
                for path, relative in files:
                    archive.write(path, relative.as_posix())
            if out.tell() > MAX_ARCHIVE_BYTES:
                raise APIError("La sauvegarde ZIP dépasse 250 Mo. Exporter le jeu de données et le modèle séparément.", 413)
            return out.getvalue()

    def restore(self, data: bytes) -> dict:
        with self.lock:
            self.refresh_jobs()
            if self.has_active_job() or self.predict_lock.locked():
                raise APIError("Arrêter les travaux avant de restaurer une sauvegarde.", 409)
            staging = Path(tempfile.mkdtemp(prefix="vision-lab-restore-", dir=self.data_dir.parent))
            old = self.data_dir.with_name(self.data_dir.name + ".previous-" + uuid.uuid4().hex)
            try:
                try:
                    archive = zipfile.ZipFile(io.BytesIO(data))
                except zipfile.BadZipFile:
                    raise APIError("Cette sauvegarde n'est pas une archive ZIP valide.")
                with archive:
                    members = archive.infolist()
                    if len(members) > 20000 or sum(m.file_size for m in members) > MAX_RESTORE_BYTES:
                        raise APIError("Sauvegarde trop volumineuse (500 Mo décompressés maximum).", 413)
                    seen = set()
                    for member in members:
                        path = PurePosixPath(member.filename)
                        if (path.is_absolute() or ".." in path.parts or "\\" in member.filename or
                            not path.parts or path.parts[0] not in ("state.json", "images", "jobs", "exports") or
                            member.filename in seen or ((member.external_attr >> 16) & 0o170000) == 0o120000):
                            raise APIError("L'archive contient un chemin interdit.")
                        seen.add(member.filename)
                        if member.is_dir():
                            (staging / member.filename).mkdir(parents=True, exist_ok=True)
                            continue
                        target = staging / member.filename
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with archive.open(member) as src, target.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                try:
                    candidate = strict_json((staging / "state.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    raise APIError("L'archive ne contient pas un projet Vision Lab valide.")
                self.validate_state(candidate, staging)
                for job in candidate["jobs"]:
                    if job["status"] in ("queued", "running"):
                        job["status"] = "stopped"
                        job["error"] = "Travail interrompu dans la sauvegarde. Relancer un nouveau travail."
                atomic_json(staging / "state.json", candidate)
                self.data_dir.rename(old)
                try:
                    staging.rename(self.data_dir)
                except Exception:
                    old.rename(self.data_dir)
                    raise
                self.state = candidate
                shutil.rmtree(old, ignore_errors=True)
                return self.get_state()
            finally:
                shutil.rmtree(staging, ignore_errors=True)

    def pi_request(self, route: str, data: bytes | None = None, mime: str | None = None) -> tuple[bytes, str]:
        with self.lock:
            project = copy.deepcopy(self.state["project"])
        if not project["pi_url"]:
            raise APIError("Renseigner l'adresse du compagnon Raspberry dans les réglages.", 409)
        base = validate_pi_url(project["pi_url"])
        parsed = urllib.parse.urlsplit(base)
        # Connect to the validated numeric address, preventing DNS rebinding.
        addresses = socket.getaddrinfo(parsed.hostname, parsed.port or 80, type=socket.SOCK_STREAM)
        if not addresses or any(not local_address(item[4][0]) for item in addresses):
            raise APIError("Adresse Raspberry hors du réseau local.", 502)
        ip = addresses[0][4][0]
        authority = f"[{ip}]" if ":" in ip else ip
        url = f"http://{authority}:{parsed.port or 80}{route}"
        headers = {"Host": parsed.netloc}
        if project.get("pi_token"):
            headers["Authorization"] = "Bearer " + project["pi_token"]
        if mime:
            headers["Content-Type"] = mime
        request = urllib.request.Request(url, data=data, headers=headers,
                                         method="POST" if data is not None else "GET")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        try:
            with opener.open(request, timeout=60 if route == "/model" else 5) as response:
                limit = MAX_IMAGE_BYTES if route == "/frame.jpg" else 1024 * 1024
                payload = response.read(limit + 1)
                if len(payload) > limit:
                    raise APIError("Réponse Raspberry trop volumineuse.", 502)
                return payload, response.headers.get_content_type()
        except urllib.error.HTTPError as exc:
            message = ""
            try:
                message = json.loads(exc.read(4096)).get("error", "")
            except Exception:
                pass
            raise APIError(f"Raspberry : {message or 'erreur HTTP ' + str(exc.code)}", 502)
        except (urllib.error.URLError, TimeoutError, socket.timeout):
            raise APIError("Le Raspberry ne répond pas. Vérifier son adresse, le réseau et le compagnon.", 502)

    def pi_status(self) -> dict:
        data, _ = self.pi_request("/health")
        try:
            result = json.loads(data)
        except ValueError:
            raise APIError("Le serveur Raspberry n'a pas renvoyé un état valide.", 502)
        if not isinstance(result, dict) or result.get("ok") is not True or result.get("name") != "vision-lab-pi":
            raise APIError("Cette adresse ne correspond pas au compagnon Vision Lab.", 502)
        return result

    def pi_frame(self) -> bytes:
        data, mime = self.pi_request("/frame.jpg")
        _, _, ext = inspect_image(data)
        if ext != "jpg":
            raise APIError("Le compagnon doit renvoyer une image JPEG.", 502)
        return data

    def pi_capture(self, payload: dict) -> dict:
        group = string(payload.get("group"), "Session")
        split = valid_split(payload.get("split", "train"))
        data = self.pi_frame()
        return self.add_image(data, "Raspberry-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".jpg", group, split)

    def pi_deploy(self, payload: dict) -> dict:
        export_id = string(payload.get("export_id"), "Identifiant export", 32)
        with self.lock:
            item = next((e for e in self.state["exports"] if e["id"] == export_id), None)
            if not item:
                raise APIError("Export introuvable.", 404)
            if item["format"] != "ncnn":
                raise APIError("Le compagnon Raspberry reçoit les exports NCNN au format ZIP.")
            data = (self.data_dir / item["file"]).read_bytes()
        if len(data) > MAX_ARCHIVE_BYTES:
            raise APIError("Export trop volumineux pour le Raspberry.", 413)
        response, _ = self.pi_request("/model", data, "application/zip")
        try:
            result = json.loads(response)
        except ValueError:
            raise APIError("Le Raspberry n'a pas confirmé le transfert.", 502)
        if not isinstance(result, dict) or result.get("ok") is not True or result.get("deployed") is not True:
            raise APIError("Le Raspberry n'a pas confirmé le déploiement.", 502)
        return result

    def has_active_job(self) -> bool:
        return any(j["status"] in ("queued", "running") for j in self.state["jobs"])

    def require_yolo(self) -> None:
        if not self.capability()["yolo"]:
            raise APIError("YOLO n'est pas installé dans cet environnement. Fermer l'application, lancer Install-YOLO.command, puis Start.command.", 409)

    def launch(self, job: dict, config: dict) -> dict:
        folder = self.data_dir / "jobs" / job["id"]
        folder.mkdir(parents=True, exist_ok=True)
        atomic_json(folder / "config.json", config)
        log_handle = (folder / "worker.log").open("ab")
        env = dict(os.environ, PYTHONUNBUFFERED="1", YOLO_CONFIG_DIR=str(folder / "settings"), YOLO_AUTOINSTALL="false")
        try:
            process = subprocess.Popen([sys.executable, str(APP_DIR / "worker.py"), "--config", str(folder / "config.json")],
                                       cwd=folder, stdout=log_handle, stderr=subprocess.STDOUT,
                                       env=env, start_new_session=True)
        except OSError as exc:
            job["status"], job["error"] = "failed", f"Impossible de démarrer le travail : {exc}"
            self.save()
            raise APIError(job["error"], 500)
        finally:
            log_handle.close()
        self.processes[job["id"]] = process
        job["status"] = "running"
        self.save()
        return self.public_job(job)

    def train(self, payload: dict) -> dict:
        self.require_yolo()
        model = payload.get("model", "yolo26n.pt")
        if model not in ("yolo26n.pt", "yolo11n.pt"):
            raise APIError("Choisir YOLO26 nano ou YOLO11 nano.")
        config = {"mode": "train", "model": model,
                  "epochs": number(payload.get("epochs", 30), "Nombre d'époques", 1, 500, integer=True),
                  "imgsz": number(payload.get("imgsz", 640), "Taille image", 128, 1280, integer=True),
                  "batch": number(payload.get("batch", 4), "Taille de lot", 1, 64, integer=True),
                  "device": payload.get("device", "auto")}
        if config["imgsz"] % 32 or config["device"] not in ("auto", "cpu", "mps"):
            raise APIError("Taille multiple de 32 et appareil auto, cpu ou mps requis.")
        if config["device"] == "mps" and sys.platform != "darwin":
            raise APIError("MPS est disponible uniquement sur les Mac compatibles.")
        with self.lock:
            self.refresh_jobs()
            if self.has_active_job():
                raise APIError("Un travail est déjà en cours. Attendre sa fin ou l'arrêter.", 409)
            job_id = uuid.uuid4().hex
            folder = self.data_dir / "jobs" / job_id
            try:
                manifest = self.snapshot_dataset(folder / "dataset")
                # Absolute path fixes Ultralytics resolving relative paths against its global datasets_dir.
                yaml_path = folder / "dataset" / "data.yaml"
                yaml_path.write_text("path: " + json.dumps(str(folder / "dataset")) + "\n" + yaml_path.read_text(encoding="utf-8"), encoding="utf-8")
            except Exception:
                shutil.rmtree(folder, ignore_errors=True)
                raise
            job = {"id": job_id, "type": "train", "status": "queued", "created_at": now(),
                   "epoch": 0, "epochs": config["epochs"], "metrics": [], "log": [],
                   "config": {k: v for k, v in config.items() if k != "mode"}, "dataset_version": manifest["version"]}
            self.state["jobs"].append(job)
            self.save()
            return self.launch(job, config)

    @staticmethod
    def csv_metrics(path: Path) -> list[dict]:
        result = []
        if not path.is_file():
            return result
        try:
            with path.open(newline="", encoding="utf-8") as handle:
                rows = csv.DictReader(handle)
                for raw in rows:
                    row = {k.strip(): v.strip() if v else "" for k, v in raw.items() if k}
                    def metric(*keys):
                        for key in keys:
                            try:
                                value = float(row[key])
                                if math.isfinite(value):
                                    return value
                            except (KeyError, ValueError):
                                pass
                        return None
                    epoch = metric("epoch")
                    if epoch is None:
                        continue
                    values = {"epoch": int(epoch), "box_loss": metric("train/box_loss"),
                              "map50": metric("metrics/mAP50(B)", "metrics/mAP50"),
                              "map5095": metric("metrics/mAP50-95(B)", "metrics/mAP50-95"),
                              "precision": metric("metrics/precision(B)", "metrics/precision"),
                              "recall": metric("metrics/recall(B)", "metrics/recall")}
                    result.append(values)
        except (OSError, csv.Error):
            return result
        return result

    def refresh_jobs(self) -> None:
        changed = False
        for job in self.state["jobs"]:
            if job["status"] not in ("running", "queued"):
                continue
            folder = self.data_dir / "jobs" / job["id"]
            if job["type"] == "train":
                metrics = self.csv_metrics(folder / "run" / "train" / "results.csv")
                if metrics != job["metrics"]:
                    job["metrics"] = metrics
                    job["epoch"] = metrics[-1]["epoch"] if metrics else 0
                    changed = True
            log_path = folder / "worker.log"
            if log_path.is_file():
                with log_path.open("rb") as handle:
                    handle.seek(max(0, log_path.stat().st_size - 24000))
                    log = handle.read().decode("utf-8", errors="replace")
                log = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", log).replace("\r", "\n").splitlines()[-80:]
                if log != job["log"]:
                    job["log"] = log
                    changed = True
            process = self.processes.get(job["id"])
            if process is None:
                job["status"], job["error"] = "stopped", "Le processus n'est plus actif. Relancer le travail."
                changed = True
            elif process.poll() is not None:
                self.processes.pop(job["id"], None)
                result = {}
                try:
                    result = json.loads((folder / "worker-result.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    pass
                if process.returncode != 0 or result.get("ok") is not True:
                    job["status"] = "failed"
                    job["error"] = result.get("error", "Le travail a échoué. Consulter le journal pour le détail.")
                elif job["type"] == "train":
                    if self.model_path(job["id"]).is_file():
                        job["status"] = "done"
                        job["model_url"] = f"/api/models/{job['id']}/file"
                    else:
                        job["status"], job["error"] = "failed", "Aucun modèle best.pt n'a été produit."
                else:
                    try:
                        exported = self.finish_export(job, result)
                        job["status"] = "done"
                        job["export_id"] = exported["id"]
                    except Exception as exc:
                        job["status"], job["error"] = "failed", str(exc)
                job["finished_at"] = now()
                changed = True
        if changed:
            self.save()

    def get_job(self, job_id: str) -> dict:
        with self.lock:
            self.refresh_jobs()
            job = next((j for j in self.state["jobs"] if j["id"] == job_id), None)
            if not job:
                raise APIError("Travail introuvable.", 404)
            return self.public_job(job)

    def stop_job(self, job_id: str) -> dict:
        with self.lock:
            self.refresh_jobs()
            job = next((j for j in self.state["jobs"] if j["id"] == job_id), None)
            if not job:
                raise APIError("Travail introuvable.", 404)
            if job["status"] not in ("running", "queued"):
                return self.public_job(job)
            process = self.processes.pop(job_id, None)
            if process and process.poll() is None:
                self.terminate(process)
            job["status"] = "stopped"
            job["finished_at"] = now()
            job["error"] = "Travail arrêté à ta demande. Les éventuels poids partiels restent dans son dossier."
            self.save()
            return self.public_job(job)

    @staticmethod
    def terminate(process: subprocess.Popen) -> None:
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=3)
        except ProcessLookupError:
            pass

    def predict(self, payload: dict) -> dict:
        self.require_yolo()
        conf = number(payload.get("conf", 0.35), "Seuil de confiance", 0.01, 0.99)
        if not self.predict_lock.acquire(blocking=False):
            raise APIError("Une détection est déjà en cours.", 409)
        temp = None
        try:
            with self.lock:
                self.refresh_jobs()
                trained = self.model_job()
                if not trained:
                    raise APIError("Entraîner un modèle avant de lancer une détection.", 409)
                temp = Path(tempfile.mkdtemp(prefix="predict-", dir=self.data_dir))
                if payload.get("image_id"):
                    img = self.image(string(payload["image_id"], "Identifiant image", 32))
                    source = temp / ("input" + Path(img["file"]).suffix)
                    shutil.copy2(self.data_dir / img["file"], source)
                elif payload.get("data_url"):
                    data, _ = decoded_data_url(payload["data_url"], MAX_IMAGE_BYTES)
                    data, _, _, ext = canonical_image(data)
                    source = temp / ("input." + ext)
                    source.write_bytes(data)
                else:
                    raise APIError("Choisir une image à tester.")
                model_dir = self.data_dir / "jobs" / trained["id"]
                manifest = json.loads((model_dir / "dataset" / "manifest.json").read_text(encoding="utf-8"))
                config = {"mode": "predict", "model_path": str(self.model_path(trained["id"])),
                          "image_path": str(source), "conf": conf, "device": "auto",
                          "classes": manifest["classes"], "yolo_to_class": manifest["yolo_to_class"]}
                config_path = temp / "config.json"
                atomic_json(config_path, config)
            with (temp / "worker.log").open("wb") as log:
                with self.lock:
                    if self.closing:
                        raise APIError("L'application est en cours de fermeture.", 503)
                    process = subprocess.Popen([sys.executable, str(APP_DIR / "worker.py"), "--config", str(config_path)],
                                               stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
                                               env=dict(os.environ, YOLO_CONFIG_DIR=str(temp / "settings"), YOLO_AUTOINSTALL="false"))
                    self.prediction_process = process
                try:
                    process.wait(timeout=120)
                except subprocess.TimeoutExpired:
                    self.terminate(process)
                    raise APIError("La détection a dépassé deux minutes. Essayer une image plus petite ou l'appareil CPU.", 504)
            try:
                result = json.loads((temp / "worker-result.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raise APIError("La détection a échoué sans résultat. Vérifier l'installation de YOLO.", 500)
            if process.returncode or result.get("ok") is not True:
                raise APIError("Détection échouée : " + result.get("error", "erreur inconnue"), 500)
            result.pop("ok", None)
            result["model_version"] = trained["dataset_version"]
            return result
        finally:
            with self.lock:
                process = self.prediction_process
                if process is not None and process.poll() is None:
                    self.terminate(process)
                self.prediction_process = None
            if temp:
                shutil.rmtree(temp, ignore_errors=True)
            self.predict_lock.release()

    def export(self, payload: dict) -> dict:
        self.require_yolo()
        fmt = payload.get("format", "ncnn")
        if fmt not in ("ncnn", "onnx", "pivision8"):
            raise APIError("Choisir PiVision 8, NCNN ou ONNX.")
        imgsz = number(payload.get("imgsz", 640), "Taille image", 128, 1280, integer=True)
        if imgsz % 32:
            raise APIError("La taille d'image doit être un multiple de 32.")
        with self.lock:
            self.refresh_jobs()
            if self.has_active_job():
                raise APIError("Attendre la fin du travail en cours avant de convertir le modèle.", 409)
            trained = self.model_job()
            if not trained:
                raise APIError("Aucun modèle entraîné disponible.", 409)
            if fmt == "pivision8":
                if trained["config"]["model"] != "yolo26n.pt":
                    raise APIError("PiVision 8 demande un entraînement YOLO26 nano.")
                imgsz = [[192, 256], [224, 288], [256, 320]]
            job_id = uuid.uuid4().hex
            folder = self.data_dir / "jobs" / job_id
            folder.mkdir(parents=True, exist_ok=True)
            model_copy = folder / "best.pt"
            shutil.copy2(self.model_path(trained["id"]), model_copy)
            manifest = self.data_dir / "jobs" / trained["id"] / "dataset" / "manifest.json"
            shutil.copy2(manifest, folder / "manifest.json")
            config = {"mode": "export", "model_path": str(model_copy), "format": fmt, "imgsz": imgsz}
            job = {"id": job_id, "type": "export", "status": "queued", "created_at": now(),
                   "epoch": 0, "epochs": 0, "metrics": [], "log": [],
                   "config": {"format": fmt, "imgsz": imgsz}, "source_job_id": trained["id"],
                   "dataset_version": trained["dataset_version"]}
            self.state["jobs"].append(job)
            self.save()
            return self.launch(job, config)

    def finish_export(self, job: dict, result: dict) -> dict:
        folder = self.data_dir / "jobs" / job["id"]
        source = Path(result.get("export_path", "")).resolve()
        if not source.is_relative_to(folder) or not source.exists():
            raise APIError("La conversion a produit un chemin de fichier invalide.")
        fmt = job["config"]["format"]
        export_id = uuid.uuid4().hex
        dest = self.data_dir / "exports" / (export_id + (".onnx" if fmt == "onnx" else ".zip"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        if fmt == "pivision8":
            from pivision_export import package
            package(source, dest, job["dataset_version"])
        elif fmt == "onnx":
            if not source.is_file() or source.suffix != ".onnx":
                raise APIError("La conversion ONNX n'a produit aucun modèle ONNX.")
            shutil.copy2(source, dest)
        else:
            if not source.is_dir() or not list(source.glob("*.param")) or not list(source.glob("*.bin")):
                raise APIError("L'export NCNN est incomplet : fichiers .param et .bin requis.")
            with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in sorted(source.rglob("*")):
                    if path.is_file() and not path.is_symlink():
                        archive.write(path, (Path(source.name) / path.relative_to(source)).as_posix())
                labels = {"classes": manifest["classes"], "yolo_to_class": manifest["yolo_to_class"]}
                archive.writestr("labels.json", json.dumps(labels, ensure_ascii=False))
                archive.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False))
                archive.writestr("README.txt", "Modèle NCNN réellement converti par Ultralytics.\n"
                    "Installer Ultralytics et ncnn sur le Raspberry. Tester avec python3 infer.py --model . --source image.jpg.\n"
                    "Ce paquet ne lance aucune commande de mouvement du robot. Vérifier la qualité sur des images indépendantes.\n")
                inference = APP_DIR / "pi" / "infer.py"
                if inference.is_file():
                    archive.write(inference, "infer.py")
        item = {"id": export_id, "format": fmt, "name": f"vision-lab-{manifest['version']}.{ 'zip' if fmt == 'ncnn' else 'onnx'}",
                "url": f"/api/exports/{export_id}/file", "file": dest.relative_to(self.data_dir).as_posix(),
                "created_at": now(), "job_id": job["id"], "dataset_version": manifest["version"]}
        if fmt == "pivision8":
            item["name"] = f"pivision8-{export_id[:12]}.zip"
        self.state["exports"].append(item)
        return item

    def close(self) -> None:
        with self.lock:
            self.closing = True
            for job_id in list(self.processes):
                self.stop_job(job_id)
            if self.prediction_process is not None and self.prediction_process.poll() is None:
                self.terminate(self.prediction_process)
            self.prediction_process = None


class Handler(BaseHTTPRequestHandler):
    server_version = "VisionLab/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    @property
    def lab(self) -> Lab:
        return self.server.lab

    def log_message(self, fmt, *args):
        # Exclude user data / tokens from request logging.
        if self.path != "/api/state":
            sys.stderr.write("%s %s\n" % (self.command, self.path.split("?")[0]))

    def guard(self) -> None:
        expected = {"127.0.0.1", "localhost", "::1"}
        host = self.headers.get("Host", "")
        try:
            parsed = urllib.parse.urlsplit("//" + host)
            if parsed.hostname not in expected or parsed.port not in (None, self.server.server_port):
                raise ValueError()
        except ValueError:
            raise APIError("Hôte local invalide.", 403)
        origin = self.headers.get("Origin")
        if origin:
            parsed = urllib.parse.urlsplit(origin)
            if parsed.scheme != "http" or parsed.netloc != host:
                raise APIError("Cette requête doit provenir de l'application locale.", 403)
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            raise APIError("Requête externe refusée.", 403)

    def json_body(self) -> dict:
        if self.headers.get_content_type() != "application/json":
            raise APIError("Le contenu doit être JSON (application/json).", 415)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise APIError("Taille de requête invalide.")
        limit = (MAX_ARCHIVE_BYTES * 4 // 3 + 4096) if self.path == "/api/restore" else (MAX_IMAGE_BYTES * 4 // 3 + 4096)
        if length < 1 or length > limit:
            raise APIError("Requête vide ou trop volumineuse.", 413)
        try:
            value = strict_json(self.rfile.read(length))
        except (ValueError, UnicodeDecodeError):
            raise APIError("Le JSON est invalide.")
        if not isinstance(value, dict):
            raise APIError("Un objet JSON est attendu.")
        return value

    def send_data(self, data: bytes, mime: str, status: int = 200, name: str | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if name:
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
            self.send_header("Content-Disposition", f'attachment; filename="{safe}"')
        if mime.startswith("text/html"):
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src 'self' blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_json(self, value: object, status: int = 200) -> None:
        self.send_data(json.dumps(value, ensure_ascii=False, allow_nan=False).encode(), "application/json; charset=utf-8", status)

    def serve_file(self, path: Path, name: str | None = None) -> None:
        if not path.is_file() or path.is_symlink():
            raise APIError("Fichier introuvable.", 404)
        mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_data(path.read_bytes(), mime, name=name)

    def dispatch(self) -> None:
        self.guard()
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        method = "GET" if self.command == "HEAD" else self.command
        if method == "GET":
            if path == "/api/health":
                self.send_json({"ok": True, "name": "vision-lab", "version": 1, "capabilities": self.lab.capability()})
            elif path == "/api/state":
                self.send_json(self.lab.get_state())
            elif path == "/api/dataset/check":
                self.send_json(self.lab.dataset_check())
            elif path == "/api/dataset/download":
                self.send_data(self.lab.dataset_download(), "application/zip", name="vision-lab-dataset.zip")
            elif path == "/api/backup":
                self.send_data(self.lab.backup(), "application/zip", name="vision-lab-backup.zip")
            elif path == "/api/pi/status":
                self.send_json(self.lab.pi_status())
            elif path == "/api/pi/frame":
                self.send_data(self.lab.pi_frame(), "image/jpeg")
            elif re.fullmatch(r"/api/images/[a-f0-9]{32}/file", path):
                with self.lab.lock:
                    self.serve_file(self.lab.data_dir / self.lab.image(path.split("/")[3])["file"])
            elif re.fullmatch(r"/api/jobs/[a-f0-9]{32}", path):
                self.send_json(self.lab.get_job(path.split("/")[3]))
            elif re.fullmatch(r"/api/models/[a-f0-9]{32}/file", path):
                job_id = path.split("/")[3]
                job = self.lab.get_job(job_id)
                if job["type"] != "train" or job["status"] != "done":
                    raise APIError("Ce modèle n'est pas terminé.", 409)
                with self.lab.lock:
                    self.serve_file(self.lab.model_path(job_id), "best.pt")
            elif re.fullmatch(r"/api/exports/[a-f0-9]{32}/file", path):
                export_id = path.split("/")[3]
                with self.lab.lock:
                    item = next((e for e in self.lab.state["exports"] if e["id"] == export_id), None)
                    if not item:
                        raise APIError("Export introuvable.", 404)
                    self.serve_file(self.lab.data_dir / item["file"], item["name"])
            elif not path.startswith("/api/"):
                relative = "index.html" if path == "/" else urllib.parse.unquote(path.lstrip("/"))
                target = (APP_DIR / "static" / relative).resolve()
                if not target.is_relative_to((APP_DIR / "static").resolve()):
                    raise APIError("Chemin interdit.", 403)
                self.serve_file(target)
            else:
                raise APIError("Route introuvable.", 404)
            return
        if method == "DELETE":
            if re.fullmatch(r"/api/images/[a-f0-9]{32}", path):
                self.send_json(self.lab.image_delete(path.split("/")[3]))
            elif re.fullmatch(r"/api/classes/\d+", path):
                self.send_json(self.lab.class_update({}, int(path.split("/")[3]), delete=True))
            else:
                raise APIError("Route introuvable.", 404)
            return
        payload = self.json_body()
        if method == "POST":
            if path == "/api/project":
                self.send_json(self.lab.project_update(payload))
            elif path == "/api/classes":
                self.send_json(self.lab.class_update(payload), 201)
            elif path == "/api/images":
                data, _ = decoded_data_url(payload.get("data_url"), MAX_IMAGE_BYTES)
                self.send_json(self.lab.add_image(data, payload.get("name", "image.png"),
                               payload.get("group", "import-"+datetime.now().strftime("%Y%m%d-%H%M")),
                               payload.get("split", "train")), 201)
            elif path == "/api/split":
                self.send_json(self.lab.split_dataset(payload))
            elif path == "/api/restore":
                data, _ = decoded_data_url(payload.get("data_url"), MAX_ARCHIVE_BYTES, "zip")
                self.send_json(self.lab.restore(data))
            elif path == "/api/pi/capture":
                self.send_json(self.lab.pi_capture(payload), 201)
            elif path == "/api/pi/deploy":
                self.send_json(self.lab.pi_deploy(payload))
            elif path == "/api/train":
                self.send_json(self.lab.train(payload), 202)
            elif path == "/api/predict":
                self.send_json(self.lab.predict(payload))
            elif path == "/api/export":
                self.send_json(self.lab.export(payload), 202)
            elif re.fullmatch(r"/api/jobs/[a-f0-9]{32}/stop", path):
                self.send_json(self.lab.stop_job(path.split("/")[3]))
            else:
                raise APIError("Route introuvable.", 404)
        elif method == "PUT" and re.fullmatch(r"/api/images/[a-f0-9]{32}", path):
            self.send_json(self.lab.image_update(path.split("/")[3], payload))
        elif method == "PATCH" and re.fullmatch(r"/api/classes/\d+", path):
            self.send_json(self.lab.class_update(payload, int(path.split("/")[3])))
        else:
            raise APIError("Route introuvable.", 404)

    def handle_request(self) -> None:
        try:
            self.dispatch()
        except APIError as exc:
            self.send_json({"error": str(exc)}, exc.status)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            import traceback
            traceback.print_exc()
            self.send_json({"error": "Erreur interne. Consulter le terminal du serveur ; tes données sont conservées."}, 500)

    do_GET = handle_request
    do_HEAD = handle_request
    do_POST = handle_request
    do_PUT = handle_request
    do_PATCH = handle_request
    do_DELETE = handle_request


class Server(ThreadingHTTPServer):
    daemon_threads = True


def main() -> None:
    parser = argparse.ArgumentParser(description="Vision Lab — application locale YOLO")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--data-dir", type=Path, default=APP_DIR / "data")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Le port doit être compris entre 1024 et 65535.")
    # Bind before reading the project: opening Start twice must never mark the
    # first server's running jobs as interrupted or rewrite its state.
    try:
        server = Server(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        parser.exit(1, f"Le port {args.port} est indisponible ({exc}). Une fenêtre Vision Lab est peut-être déjà ouverte.\n")
    lock_handle = None
    try:
        import fcntl
        directory = args.data_dir.resolve()
        directory.parent.mkdir(parents=True, exist_ok=True)
        lock_handle = (directory.parent / ("." + directory.name + ".vision-lab.lock")).open("a+")
        fcntl.flock(lock_handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, ImportError):
        server.server_close()
        if lock_handle:
            lock_handle.close()
        parser.exit(1, "Ce dossier de données est déjà ouvert par une autre instance de Vision Lab.\n")
    try:
        lab = Lab(args.data_dir)
    except Exception:
        server.server_close()
        lock_handle.close()
        raise
    server.lab = lab
    print(f"Vision Lab : http://127.0.0.1:{args.port}", flush=True)
    print(f"Données persistantes : {lab.data_dir}", flush=True)
    print("Ctrl+C pour fermer. Aucun entraînement n'est simulé.", flush=True)
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        lab.close()
        server.server_close()
        lock_handle.close()


if __name__ == "__main__":
    main()
