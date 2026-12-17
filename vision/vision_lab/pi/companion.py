#!/usr/bin/env python3
"""Passerelle locale caméra / modèles Vision Lab. Ne commande jamais le robot."""
from __future__ import annotations

import argparse
import hashlib
import hmac
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import stat
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
import uuid
import zipfile

MAX_UPLOAD = 250 * 1024 * 1024
MAX_EXPANDED = 512 * 1024 * 1024
MAX_FILES = 1000
MAX_FRAME = 15 * 1024 * 1024


class CameraError(Exception):
    pass


class ArchiveError(Exception):
    pass


class CameraSource:
    """Une seule caméra partagée par les demandes HTTP, ouverte à la demande."""

    def __init__(self, kind="opencv", index=0, frame_file=None, width=1280, height=720):
        self.kind, self.index = kind, index
        self.frame_file = Path(frame_file).expanduser() if frame_file else None
        self.width, self.height = width, height
        self.lock = threading.Lock()
        self.camera = None
        self.available = False

    def capture(self):
        with self.lock:
            try:
                data = self._capture()
                if not data or len(data) > MAX_FRAME or not data.startswith(b"\xff\xd8"):
                    raise CameraError("La source caméra ne fournit pas une image JPEG valide (15 Mo maximum).")
                self.available = True
                return data
            except CameraError:
                self.available = False
                raise
            except Exception as exc:
                self.available = False
                raise CameraError("Impossible de lire la caméra. Vérifie son branchement et qu'elle est libre.") from exc

    def _capture(self):
        if self.kind == "file":
            if not self.frame_file or not self.frame_file.is_file():
                raise CameraError("L'image JPEG partagée n'existe pas encore.")
            with self.frame_file.open("rb") as source:
                return source.read(MAX_FRAME + 1)
        if self.kind == "picamera2":
            if importlib.util.find_spec("picamera2") is None:
                raise CameraError("Picamera2 manque. Sur le Pi : sudo apt install python3-picamera2.")
            from picamera2 import Picamera2
            if self.camera is None:
                camera = Picamera2(self.index)
                try:
                    camera.configure(camera.create_video_configuration(main={"size": (self.width, self.height)}))
                    camera.start()
                    self.camera = camera
                except Exception:
                    camera.close()
                    raise
            stream = io.BytesIO()
            self.camera.capture_file(stream, format="jpeg")
            return stream.getvalue()
        if importlib.util.find_spec("cv2") is None:
            raise CameraError("OpenCV manque. Sur le Pi : sudo apt install python3-opencv.")
        import cv2
        if self.camera is None:
            camera = cv2.VideoCapture(self.index)
            if not camera.isOpened():
                camera.release()
                raise CameraError("Caméra USB inaccessible. Vérifie son index et qu'aucun autre programme ne l'utilise.")
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.camera = camera
        ok, frame = self.camera.read()
        if not ok:
            self.camera.release()
            self.camera = None
            raise CameraError("La caméra n'a pas fourni d'image. Rebranche-la puis réessaie.")
        ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if not ok:
            raise CameraError("Impossible d'encoder l'image caméra en JPEG.")
        return encoded.tobytes()

    def close(self):
        with self.lock:
            if self.camera is not None:
                if self.kind == "picamera2":
                    self.camera.stop()
                    self.camera.close()
                else:
                    self.camera.release()
                self.camera = None


def safe_members(archive):
    """Validation avant toute écriture : traversal, liens, doublons et ZIP bombs."""
    members = archive.infolist()
    if not members or len(members) > MAX_FILES:
        raise ArchiveError("Archive vide ou contenant trop de fichiers (1 000 maximum).")
    total, seen, paths = 0, set(), []
    for item in members:
        raw = item.filename
        path = PurePosixPath(raw)
        if (not raw or len(raw) > 512 or "\\" in raw or raw.startswith("/")
                or any(part in ("..", ".") or ":" in part for part in raw.split("/") if part)
                or any(ord(char) < 32 for char in raw)):
            raise ArchiveError("L'archive contient un chemin interdit.")
        if not path.parts or path.is_absolute():
            raise ArchiveError("L'archive contient un chemin interdit.")
        normalized = str(path)
        if normalized in seen:
            raise ArchiveError("L'archive contient plusieurs fois le même chemin.")
        seen.add(normalized)
        mode = (item.external_attr >> 16) & 0xFFFF
        if stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise ArchiveError("Les liens et les fichiers spéciaux sont interdits dans l'archive.")
        if item.flag_bits & 1:
            raise ArchiveError("Les archives chiffrées ne sont pas acceptées.")
        total += item.file_size
        if item.file_size > MAX_UPLOAD or total > MAX_EXPANDED:
            raise ArchiveError("L'archive décompressée dépasse la limite de 512 Mo.")
        paths.append((item, path))
    files = {str(path) for item, path in paths if not item.is_dir()}
    if any(str(parent) in files for _, path in paths for parent in path.parents if str(parent) != "."):
        raise ArchiveError("Un fichier et un dossier utilisent le même chemin dans l'archive.")
    pairs = [path.parent for item, path in paths if path.name == "model.ncnn.param" and not item.is_dir()
             and str(path.parent / "model.ncnn.bin") in files]
    if len(pairs) != 1:
        raise ArchiveError("Un seul modèle NCNN est attendu : model.ncnn.param et model.ncnn.bin dans le même dossier.")
    return paths, pairs[0]


def install_archive(archive_file, data_dir):
    """Installe une version distincte puis remplace seulement le pointeur courant."""
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".extract-", dir=data_dir))
    destination = None
    try:
        with zipfile.ZipFile(archive_file) as archive:
            members, model_rel = safe_members(archive)
            for item, path in members:
                target = stage.joinpath(*path.parts)
                if item.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, length=1024 * 1024)
                target.chmod(0o600)
            model_dir = stage.joinpath(*model_rel.parts)
            with (model_dir / "model.ncnn.param").open("rb") as param_file:
                if param_file.read(32).splitlines()[0].strip() != b"7767517":
                    raise ArchiveError("Le fichier de paramètres n'est pas au format NCNN attendu.")
            if (model_dir / "model.ncnn.bin").stat().st_size == 0:
                raise ArchiveError("Les poids NCNN sont vides.")
        model_id = time.strftime("%Y%m%d-%H%M%S", time.gmtime()) + "-" + uuid.uuid4().hex[:8]
        destination = data_dir / (model_id + "_ncnn_model")
        os.replace(stage, destination)
        metadata = {
            "id": model_id, "path": destination.name,
            "model_subdir": str(model_rel), "created_at": time.time(),
            "sha256": _file_sha256(archive_file),
        }
        pointer = data_dir / (".current-" + uuid.uuid4().hex + ".json")
        try:
            with pointer.open("w", encoding="utf-8") as output:
                json.dump(metadata, output, ensure_ascii=False)
                output.flush()
                os.fsync(output.fileno())
            pointer.chmod(0o600)
            os.replace(pointer, data_dir / "current.json")
        finally:
            pointer.unlink(missing_ok=True)
        return {"ok": True, "model_id": model_id,
                "files": sum(not item.is_dir() for item, _ in members),
                "deployed": True, "active": False}
    except (zipfile.BadZipFile, RuntimeError, IndexError) as exc:
        if destination:
            shutil.rmtree(destination, ignore_errors=True)
        raise ArchiveError("Archive ZIP ou modèle NCNN invalide.") from exc
    except Exception:
        if destination:
            shutil.rmtree(destination, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class CompanionServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, token, camera, data_dir):
        self.token = token
        self.camera = camera
        self.data_dir = Path(data_dir).expanduser().resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.deploy_lock = threading.Lock()
        super().__init__(address, CompanionHandler)


class CompanionHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "VisionLabPi/1"

    def setup(self):
        super().setup()
        self.connection.settimeout(20)

    def _reply(self, status, content, content_type="application/json; charset=utf-8"):
        if isinstance(content, dict):
            content = json.dumps(content, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        self.wfile.write(content)

    def _authorized(self):
        provided = self.headers.get("Authorization", "")
        expected = "Bearer " + self.server.token
        if not hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8")):
            self._reply(401, {"error": "Jeton Raspberry absent ou incorrect."})
            return False
        return True

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/health":
            model = {"available": False}
            try:
                pointer = json.loads((self.server.data_dir / "current.json").read_text("utf-8"))
                if (self.server.data_dir / pointer["path"]).is_dir():
                    model = {"available": True, "id": pointer["id"]}
            except (OSError, ValueError, KeyError, TypeError):
                pass
            self._reply(200, {"ok": True, "name": "vision-lab-pi", "version": 1,
                              "camera_available": self.server.camera.available,
                              "camera_mode": self.server.camera.kind,
                              "auth_required": True, "model": model})
        elif path == "/frame.jpg":
            if not self._authorized():
                return
            try:
                self._reply(200, self.server.camera.capture(), "image/jpeg")
            except CameraError as exc:
                self._reply(503, {"error": str(exc)})
        else:
            self._reply(404, {"error": "Route inconnue."})

    def do_POST(self):
        if urlsplit(self.path).path != "/model":
            self._reply(404, {"error": "Route inconnue."})
            return
        if not self._authorized():
            return
        if self.headers.get("Transfer-Encoding"):
            self._reply(400, {"error": "Envoi par blocs non accepté. Content-Length est requis."})
            return
        if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/zip":
            self._reply(415, {"error": "Le modèle doit être une archive application/zip."})
            return
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._reply(411, {"error": "Content-Length est requis."})
            return
        if size <= 0 or size > MAX_UPLOAD:
            self._reply(413, {"error": "L'archive modèle doit peser entre 1 octet et 250 Mo."})
            return
        upload_path = None
        try:
            with tempfile.NamedTemporaryFile(prefix=".upload-", suffix=".zip", dir=self.server.data_dir,
                                             delete=False) as upload:
                upload_path = Path(upload.name)
                remaining = size
                while remaining:
                    chunk = self.rfile.read(min(remaining, 1024 * 1024))
                    if not chunk:
                        raise ArchiveError("Le transfert du modèle a été interrompu.")
                    upload.write(chunk)
                    remaining -= len(chunk)
            with self.server.deploy_lock:
                result = install_archive(upload_path, self.server.data_dir)
            self._reply(201, result)
        except ArchiveError as exc:
            self._reply(400, {"error": str(exc)})
        except (TimeoutError, socket.timeout):
            self._reply(408, {"error": "Le transfert du modèle a expiré."})
        except OSError:
            self._reply(500, {"error": "Impossible de stocker le modèle. Vérifie l'espace libre et les permissions."})
        finally:
            if upload_path:
                upload_path.unlink(missing_ok=True)

    def log_message(self, format, *args):
        # Les jetons ne sont jamais journalisés.
        print("Pi · " + (format % args), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Caméra et réception de modèles Vision Lab sur le Raspberry.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--token", default=os.environ.get("VISION_LAB_PI_TOKEN", ""))
    parser.add_argument("--data-dir", default=str(Path.home() / "vision-lab-models"))
    parser.add_argument("--camera", choices=("opencv", "picamera2", "file"), default="opencv")
    parser.add_argument("--camera-index", type=int, default=0)
    parser.add_argument("--frame-file", help="JPEG actualisé par ton script caméra existant (mode file).")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    args = parser.parse_args()
    if len(args.token) < 16 or any(ord(char) < 33 or ord(char) > 126 for char in args.token):
        parser.error("VISION_LAB_PI_TOKEN ou --token doit contenir au moins 16 caractères ASCII sans espace.")
    if args.camera == "file" and not args.frame_file:
        parser.error("--frame-file est requis avec --camera file.")
    if not 1 <= args.port <= 65535 or not 32 <= args.width <= 4096 or not 32 <= args.height <= 4096:
        parser.error("Port ou dimensions caméra invalides.")
    camera = CameraSource(args.camera, args.camera_index, args.frame_file, args.width, args.height)
    try:
        camera.capture()
    except CameraError as exc:
        print("Caméra à vérifier : " + str(exc), flush=True)
    server = CompanionServer((args.host, args.port), args.token, camera, args.data_dir)
    print(f"Vision Lab Pi prêt · port {args.port} · modèles dans {server.data_dir}", flush=True)
    print("Réception de modèles uniquement. Aucune activation du robot.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPasserelle arrêtée.", flush=True)
    finally:
        server.server_close()
        camera.close()


if __name__ == "__main__":
    main()
