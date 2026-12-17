"""Tests du transport et des archives ; les poids factices ne testent pas YOLO."""
from __future__ import annotations

import http.client
import io
import json
from pathlib import Path
import stat
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

from companion import ArchiveError, CameraSource, CompanionServer, install_archive, safe_members


TOKEN = "test-token-vision-lab-1234"


def model_zip(extra=None):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("best_ncnn_model/model.ncnn.param", "7767517\n0 0\n")
        archive.writestr("best_ncnn_model/model.ncnn.bin", b"FAKE TEST WEIGHTS")
        archive.writestr("labels.json", '{"classes": [], "yolo_to_class": []}')
        if extra:
            extra(archive)
    return output.getvalue()


class CompanionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        # Le compagnon vérifie le conteneur JPEG ; le décodage est fait côté Mac.
        self.frame = self.base / "frame.jpg"
        self.frame.write_bytes(b"\xff\xd8JPEG TEST\xff\xd9")
        self.camera = CameraSource(kind="file", frame_file=self.frame)
        self.camera.capture()
        self.server = CompanionServer(("127.0.0.1", 0), TOKEN, self.camera, self.base / "models")
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.camera.close()
        self.temp.cleanup()

    def request(self, method, path, body=None, authorized=True, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        request_headers = dict(headers or {})
        if authorized:
            request_headers["Authorization"] = "Bearer " + TOKEN
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        status, data = response.status, response.read()
        connection.close()
        return status, data

    def deploy(self, raw):
        return self.request("POST", "/model", raw, headers={"Content-Type": "application/zip"})

    def test_health_is_public_without_secrets(self):
        status, body = self.request("GET", "/health", authorized=False)
        state = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(state["auth_required"])
        self.assertTrue(state["camera_available"])
        self.assertNotIn(TOKEN.encode(), body)
        self.assertNotIn(str(self.base).encode(), body)

    def test_frame_requires_token(self):
        self.assertEqual(self.request("GET", "/frame.jpg", authorized=False)[0], 401)
        status, frame = self.request("GET", "/frame.jpg")
        self.assertEqual(status, 200)
        self.assertEqual(frame, self.frame.read_bytes())

    def test_model_requires_token(self):
        status, _ = self.request("POST", "/model", model_zip(), authorized=False,
                                 headers={"Content-Type": "application/zip"})
        self.assertEqual(status, 401)
        self.assertFalse((self.server.data_dir / "current.json").exists())

    def test_deploy_is_atomic_and_does_not_activate_robot(self):
        status, body = self.deploy(model_zip())
        self.assertEqual(status, 201)
        result = json.loads(body)
        self.assertTrue(result["deployed"])
        self.assertFalse(result["active"])
        pointer = self.server.data_dir / "current.json"
        before = pointer.read_bytes()
        state = json.loads(before)
        self.assertEqual(state["id"], result["model_id"])
        self.assertTrue((self.server.data_dir / state["path"] / "best_ncnn_model/model.ncnn.bin").exists())
        self.assertEqual(self.deploy(b"invalid zip")[0], 400)
        self.assertEqual(pointer.read_bytes(), before)
        status, _ = self.deploy(model_zip())
        self.assertEqual(status, 201)
        self.assertNotEqual(pointer.read_bytes(), before)
        self.assertTrue((self.server.data_dir / state["path"]).is_dir())
        self.assertFalse(any(self.server.data_dir.glob(".upload-*")))
        self.assertFalse(any(self.server.data_dir.glob(".extract-*")))

    def test_path_traversal_rejected(self):
        raw = model_zip(lambda archive: archive.writestr("../outside.txt", "unsafe"))
        self.assertEqual(self.deploy(raw)[0], 400)
        self.assertFalse((self.base / "outside.txt").exists())

    def test_symbolic_link_rejected(self):
        def add_link(archive):
            member = zipfile.ZipInfo("link")
            member.create_system = 3
            member.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(member, "../../outside")
        self.assertEqual(self.deploy(model_zip(add_link))[0], 400)

    def test_expanded_size_is_bounded(self):
        raw = model_zip(lambda archive: archive.writestr("large.txt", "x" * 5000))
        with patch("companion.MAX_EXPANDED", 4096):
            self.assertEqual(self.deploy(raw)[0], 400)

    def test_upload_size_is_bounded_before_reading(self):
        with patch("companion.MAX_UPLOAD", 16):
            status, _ = self.request("POST", "/model", b"", headers={"Content-Type": "application/zip", "Content-Length": "100"})
        self.assertEqual(status, 413)

    def test_other_model_formats_rejected(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("model.onnx", "not ncnn")
        self.assertEqual(self.deploy(output.getvalue())[0], 400)

    def test_directory_cannot_replace_model_weights(self):
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w") as archive:
            archive.writestr("best_ncnn_model/model.ncnn.param", "7767517\n0 0\n")
            archive.writestr("best_ncnn_model/model.ncnn.bin/", "")
        self.assertEqual(self.deploy(output.getvalue())[0], 400)

    def test_conflicting_paths_rejected(self):
        raw = model_zip(lambda archive: (archive.writestr("folder", "file"),
                                        archive.writestr("folder/other.txt", "nested")))
        self.assertEqual(self.deploy(raw)[0], 400)


if __name__ == "__main__":
    unittest.main()
