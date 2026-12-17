"""Vrais échanges HTTP Mac → compagnon Pi avec fichiers locaux, sans matériel.

Le JPEG est un fichier réel. Le ZIP utilise des poids factices uniquement pour
vérifier le transport, la confirmation et les refus ; il n'évalue pas YOLO.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import uuid
import zipfile

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
sys.path.insert(0, str(APP / "pi"))
from server import Handler, Lab, Server
from companion import CameraSource, CompanionServer

TOKEN = "bridge-test-token-vision-lab-1234"
JPEG = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwg"
    "JC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIy"
    "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAXACUDASIA"
    "AhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQID"
    "AAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdI"
    "SUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5"
    "usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAA"
    "AAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMz"
    "UvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6"
    "goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn"
    "6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDnqKKKZ4AUUUUAFFFFABRRRQAUUUUAFFFFAH//2Q=="
)


class PiBridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        frame = self.root / "camera-original.jpg"
        frame.write_bytes(JPEG)
        self.camera = CameraSource(kind="file", frame_file=frame)
        self.camera.capture()
        self.pi = CompanionServer(("127.0.0.1", 0), TOKEN, self.camera, self.root / "pi-models")
        self.pi_thread = threading.Thread(target=self.pi.serve_forever, daemon=True)
        self.pi_thread.start()
        self.lab = Lab(self.root / "mac-data")
        self.mac = Server(("127.0.0.1", 0), Handler)
        self.mac.lab = self.lab
        self.mac_thread = threading.Thread(target=self.mac.serve_forever, daemon=True)
        self.mac_thread.start()
        self.mac_url = f"http://127.0.0.1:{self.mac.server_port}"
        self.pi_url = f"http://127.0.0.1:{self.pi.server_port}"
        self.configure(TOKEN)

    def tearDown(self):
        self.lab.close()
        self.mac.shutdown()
        self.pi.shutdown()
        self.mac.server_close()
        self.pi.server_close()
        self.mac_thread.join(timeout=2)
        self.pi_thread.join(timeout=2)
        self.camera.close()
        self.temp.cleanup()

    def request(self, route, body=None):
        headers = {"Origin": self.mac_url}
        if body is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.mac_url + route,
                                          data=json.dumps(body).encode() if body is not None else None,
                                          headers=headers)
        try:
            response = urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            raw = response.read()
            content = json.loads(raw) if response.headers.get_content_type() == "application/json" else raw
            return response.status, content

    def configure(self, token):
        status, project = self.request("/api/project", {"pi_url": self.pi_url, "pi_token": token})
        self.assertEqual(status, 200)
        self.assertNotIn("pi_token", project)
        self.assertTrue(project["pi_token_set"])

    def export_fixture(self, unsafe=False):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("best_ncnn_model/model.ncnn.param", "7767517\n0 0\n")
            archive.writestr("best_ncnn_model/model.ncnn.bin", b"TRANSPORT FIXTURE - NOT INFERENCE WEIGHTS")
            archive.writestr("labels.json", '{"classes":[{"id":4,"name":"écrou","color":"#257459"}],"yolo_to_class":[4]}')
            if unsafe:
                archive.writestr("../escaped.txt", "must never be written")
        export_id = uuid.uuid4().hex
        relative = "exports/" + export_id + ".zip"
        target = self.lab.data_dir / relative
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(raw.getvalue())
        export = {"id": export_id, "format": "ncnn", "name": "bridge-fixture.zip",
                  "url": f"/api/exports/{export_id}/file", "file": relative}
        self.lab.mutate(lambda state: state["exports"].append(export))
        return export_id, raw.getvalue()

    def deploy(self, export_id):
        return self.request("/api/pi/deploy", {"export_id": export_id})

    def test_authenticated_capture_preserves_original_dimensions_and_bytes(self):
        self.configure("wrong-token-123456789")
        # La santé publique ne suffit pas à confirmer le jeton caméra.
        self.assertEqual(self.request("/api/pi/status")[0], 200)
        status, error = self.request("/api/pi/capture", {"group": "scene-1"})
        self.assertEqual(status, 502)
        self.assertIn("Jeton", error["error"])
        self.assertEqual(self.lab.state["images"], [])
        self.configure(TOKEN)
        status, image = self.request("/api/pi/capture", {"group": "scene-1", "split": "val"})
        self.assertEqual(status, 201)
        self.assertEqual((image["width"], image["height"]), (37, 23))
        self.assertEqual(image["group"], "scene-1")
        self.assertEqual(image["split"], "val")
        self.assertFalse(image["reviewed"])
        self.assertEqual(self.request(image["url"]), (200, JPEG))
        _, state = self.request("/api/state")
        self.assertNotIn("pi_token", state["project"])
        self.assertNotIn(TOKEN, json.dumps(state))

    def test_zip_transfer_is_confirmed_by_the_real_companion(self):
        export_id, raw = self.export_fixture()
        status, result = self.deploy(export_id)
        self.assertEqual(status, 200)
        self.assertTrue(result["ok"])
        self.assertTrue(result["deployed"])
        self.assertFalse(result["active"])
        pointer = json.loads((self.pi.data_dir / "current.json").read_text())
        self.assertEqual(pointer["id"], result["model_id"])
        self.assertEqual(pointer["sha256"], hashlib.sha256(raw).hexdigest())
        installed = self.pi.data_dir / pointer["path"]
        self.assertEqual((installed / "best_ncnn_model/model.ncnn.bin").read_bytes(),
                         b"TRANSPORT FIXTURE - NOT INFERENCE WEIGHTS")
        self.assertEqual(json.loads((installed / "labels.json").read_text())["yolo_to_class"], [4])
        _, health = self.request("/api/pi/status")
        self.assertEqual(health["model"], {"available": True, "id": result["model_id"]})

    def test_rejected_archive_keeps_previous_model(self):
        good_id, _ = self.export_fixture()
        self.assertEqual(self.deploy(good_id)[0], 200)
        pointer = self.pi.data_dir / "current.json"
        previous = pointer.read_bytes()
        bad_id, _ = self.export_fixture(unsafe=True)
        status, error = self.deploy(bad_id)
        self.assertEqual(status, 502)
        self.assertIn("chemin interdit", error["error"])
        self.assertEqual(pointer.read_bytes(), previous)
        self.assertFalse(list(self.root.rglob("escaped.txt")))
        self.assertFalse(list(self.pi.data_dir.glob(".upload-*")))
        self.assertFalse(list(self.pi.data_dir.glob(".extract-*")))

    def test_wrong_token_cannot_replace_previous_model(self):
        export_id, _ = self.export_fixture()
        self.assertEqual(self.deploy(export_id)[0], 200)
        pointer = self.pi.data_dir / "current.json"
        previous = pointer.read_bytes()
        self.configure("wrong-token-123456789")
        status, error = self.deploy(export_id)
        self.assertEqual(status, 502)
        self.assertIn("Jeton", error["error"])
        self.assertEqual(pointer.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
