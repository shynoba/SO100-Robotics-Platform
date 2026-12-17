"""Meaningful integration checks: real HTTP, persistence and portable YOLO data."""
import base64
import copy
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP))
from server import APIError, Lab, Server, Handler, now, canonical_image, embedded_orientation

try:
    from PIL import Image
except ImportError:
    Image = None


def png(color):
    # A valid 4×3 PNG generated using the standard library, without Pillow.
    import struct
    import zlib
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name+data) & 0xffffffff)
    pixels = b"".join(b"\0"+bytes(color)*4 for _ in range(3))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 3, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.lab = Lab(Path(self.temp.name) / "data")
        self.server = Server(("127.0.0.1", 0), Handler)
        self.server.lab = self.lab
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.lab.close()
        self.server.shutdown()
        self.server.server_close()
        self.temp.cleanup()

    def request(self, path, body=None, method=None, headers=None):
        request = urllib.request.Request(self.base+path,
            data=json.dumps(body).encode() if body is not None else None,
            method=method, headers={"Content-Type": "application/json", **(headers or {})})
        try:
            response = urllib.request.urlopen(request, timeout=5)
        except urllib.error.HTTPError as exc:
            response = exc
        with response:
            data = response.read()
            value = json.loads(data) if response.headers.get_content_type() == "application/json" else data
            return response.status, value

    def add(self, color, group, split="train", reviewed=True, class_id=0):
        _, image = self.request("/api/images", {"name":"sample.png", "group":group,"split":split,
            "data_url":"data:image/png;base64,"+base64.b64encode(png(color)).decode()})
        self.assertIn("id", image)
        status, image = self.request("/api/images/"+image["id"], {"reviewed": reviewed,
            "boxes":[{"class_id":class_id,"x":0.1,"y":0.2,"w":0.3,"h":0.4}]}, "PUT")
        self.assertEqual(status, 200)
        return image

    def ready(self):
        self.request("/api/classes", {"name":"écrou"})
        train1 = self.add((255,0,0), "session-a")
        train2 = self.add((0,255,0), "session-a")
        val = self.add((0,0,255), "session-b", "val")
        return train1, train2, val

    def test_empty_state_no_simulation_and_dependency_errors(self):
        status, state = self.request("/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(state["images"], [])
        self.assertFalse(state["model"]["available"])
        self.assertFalse(self.request("/api/dataset/check")[1]["ready"])
        if importlib.util.find_spec("ultralytics") is None:
            self.assertEqual(self.request("/api/train", {})[0], 409)
            self.assertEqual(self.request("/api/export", {})[0], 409)
            self.assertEqual(self.request("/api/predict", {})[0], 409)

    def test_readiness_group_leakage_and_transactional_put(self):
        first, _, val = self.ready()
        self.assertTrue(self.request("/api/dataset/check")[1]["ready"])
        before = copy.deepcopy(self.lab.image(first["id"]))
        status, _ = self.request("/api/images/"+first["id"], {"boxes": [], "split":"bad"}, "PUT")
        self.assertEqual(status, 400)
        self.assertEqual(before, self.lab.image(first["id"]))
        self.request("/api/images/"+val["id"], {"group":"session-a"}, "PUT")
        check = self.request("/api/dataset/check")[1]
        self.assertFalse(check["ready"])
        self.assertTrue(any("session" in msg for msg in check["errors"]))
        self.assertEqual(self.request("/api/dataset/download")[0], 409)
        self.request("/api/images/"+first["id"], {"boxes":[]}, "PUT")
        self.assertFalse(self.lab.image(first["id"])["reviewed"])

    def test_contiguous_yolo_mapping_and_negative_labels(self):
        self.request("/api/classes", {"name":"unused"})
        self.request("/api/classes/0", method="DELETE")
        self.request("/api/classes", {"name":"écrou"})
        self.assertEqual(self.lab.state["project"]["classes"][0]["id"], 1)
        first = self.add((1,2,3), "a", class_id=1)
        self.add((4,5,6), "a", class_id=1)
        val = self.add((7,8,9), "b", "val", class_id=1)
        self.request("/api/images/"+val["id"], {"boxes":[],"reviewed":True}, "PUT")
        self.add((10,11,12), "c", reviewed=False, class_id=1)
        status, data = self.request("/api/dataset/download")
        self.assertEqual(status, 200)
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(manifest["yolo_to_class"], [1])
            self.assertEqual(len(manifest["images"]), 3)
            self.assertEqual(archive.read("labels/val/"+val["id"]+".txt"), b"")
            label = archive.read("labels/train/"+first["id"]+".txt").decode()
            self.assertTrue(label.startswith("0 0.25000000 0.40000000 0.30000000 0.40000000"))
        self.assertEqual(self.request("/api/classes/1", method="DELETE")[0],409)

    def test_backup_restore_rejects_traversal_preserves_original(self):
        self.ready()
        _, backup = self.request("/api/backup")
        self.request("/api/project", {"name":"changed", "pi_token":"secret"})
        state = self.request("/api/state")[1]
        self.assertTrue(state["project"]["pi_token_set"])
        self.assertNotIn("secret", json.dumps(state))
        malicious = io.BytesIO()
        with zipfile.ZipFile(malicious, "w") as archive:
            archive.writestr("../outside", "bad")
        self.assertEqual(self.request("/api/restore", {"data_url":"data:application/zip;base64,"+
            base64.b64encode(malicious.getvalue()).decode()})[0], 400)
        self.assertEqual(self.lab.state["project"]["name"], "changed")
        status, state = self.request("/api/restore", {"data_url":"data:application/zip;base64,"+
            base64.b64encode(backup).decode()})
        self.assertEqual(status, 200)
        self.assertEqual(state["project"]["name"], "Mon robot")
        reopened = Lab(self.lab.data_dir)
        self.assertEqual(len(reopened.state["images"]), 3)
        self.assertTrue(reopened.dataset_check()["ready"])

    def test_local_origin_input_validation_and_duplicate_leakage(self):
        self.assertEqual(self.request("/api/state", headers={"Host":"evil.example"})[0],403)
        self.assertEqual(self.request("/api/classes", {"name":"x"}, headers={"Origin":"https://evil.example"})[0],403)
        self.assertEqual(self.request("/api/project", {"pi_url":"http://8.8.8.8:8766"})[0],400)
        self.assertEqual(self.request("/api/images", {"data_url":"data:image/svg+xml;base64,PHN2Zz4="})[0],400)
        first, _, _ = self.ready()
        status, duplicate = self.request("/api/images", {"name":"duplicate.png", "group":"c", "split":"val",
            "data_url":"data:image/png;base64,"+base64.b64encode(png((255,0,0))).decode()})
        self.assertEqual(status, 201)
        self.assertTrue(duplicate["duplicate"])
        self.assertEqual(duplicate["id"],first["id"])
        self.assertEqual(len(self.lab.state["images"]),3)
        # Older/imported backups may contain duplicates: readiness still detects leakage.
        legacy = copy.deepcopy(self.lab.image(first["id"]))
        legacy.update(id="b"*32, file="images/"+"b"*32+".png", group="c", split="val")
        (self.lab.data_dir/legacy["file"]).write_bytes(png((255,0,0)))
        self.lab.mutate(lambda state:state["images"].append(legacy))
        self.assertTrue(any("identique" in s for s in self.lab.dataset_check()["errors"]))

    def test_deterministic_group_split_and_immutable_snapshot(self):
        self.ready()
        self.add((15,16,17), "session-c", "test")
        self.assertEqual(self.request("/api/split", {"validation":20,"test":10})[0],200)
        split1 = {i["id"]: i["split"] for i in self.lab.state["images"]}
        self.request("/api/split", {"validation":20,"test":10})
        self.assertEqual(split1, {i["id"]:i["split"] for i in self.lab.state["images"]})
        # Select train group with two images so snapshot is ready independent of hashed ordering.
        self.request("/api/split", {"validation":20,"test":0})
        for img in self.lab.state["images"]:
            self.lab.image_update(img["id"], {"split":"train" if img["group"]=="session-a" else "val"})
        folder = Path(self.temp.name)/"snapshot"
        with self.lab.lock:
            manifest = self.lab.snapshot_dataset(folder)
        self.lab.class_update({"name":"renamed"},0)
        self.assertEqual(json.loads((folder/"manifest.json").read_text())["classes"][0]["name"],"écrou")
        self.assertEqual(manifest["version"], json.loads((folder/"manifest.json").read_text())["version"])

    def test_real_process_stop_and_restart_never_done(self):
        job_id = "a"*32
        job = {"id":job_id,"type":"train","status":"running","created_at":now(),
               "epoch":0,"epochs":2,"metrics":[],"log":[]}
        process = subprocess.Popen([sys.executable,"-c","import time; time.sleep(60)"],start_new_session=True)
        self.lab.state["jobs"].append(job)
        self.lab.processes[job_id]=process
        self.lab.save()
        status, result = self.request("/api/jobs/"+job_id+"/stop",{})
        self.assertEqual(status,200)
        self.assertEqual(result["status"],"stopped")
        self.assertIsNotNone(process.poll())
        job["status"]="running"
        self.lab.save()
        self.assertEqual(Lab(self.lab.data_dir).state["jobs"][0]["status"],"stopped")

    def test_reads_actual_metrics_csv(self):
        path=Path(self.temp.name)/"results.csv"
        path.write_text("epoch, train/box_loss, metrics/mAP50(B), metrics/mAP50-95(B), metrics/precision(B), metrics/recall(B)\n1, 2.2, 0.4, 0.2, 0.5, 0.6\n")
        metrics=Lab.csv_metrics(path)
        self.assertEqual(metrics,[{"epoch":1,"box_loss":2.2,"map50":0.4,"map5095":0.2,"precision":0.5,"recall":0.6}])

    @unittest.skipUnless(Image is not None, "Pillow facultatif absent")
    def test_exif_photo_pixels_dimensions_and_dedup_match_annotations(self):
        photo = Image.new("RGB", (80, 40), "blue")
        for x in range(40):
            for y in range(40):
                photo.putpixel((x,y), (255,0,0))
        exif = Image.Exif()
        exif[274] = 6  # Rotate 90 degrees clockwise when displayed.
        source = io.BytesIO()
        photo.save(source, format="JPEG", quality=98, subsampling=0, exif=exif)
        data = source.getvalue()
        self.assertEqual(embedded_orientation(data),6)
        result = self.lab.add_image(data,"portrait.jpg","a")
        self.assertEqual((result["width"],result["height"]),(40,80))
        stored = (self.lab.data_dir/self.lab.image(result["id"])["file"]).read_bytes()
        with Image.open(io.BytesIO(stored)) as upright:
            self.assertNotIn(274,upright.getexif())
            top,bottom=upright.getpixel((20,10)),upright.getpixel((20,70))
            self.assertGreater(top[0],top[2])
            self.assertGreater(bottom[2],bottom[0])
        self.assertTrue(self.lab.add_image(data,"repeat.jpg","b")["duplicate"])
        self.assertEqual(self.lab.add_image(stored,"canonical.jpg","c")["id"],result["id"])
        # Mirrored orientation must be materialized even when dimensions do not swap.
        exif[274]=2
        mirrored=io.BytesIO()
        photo.save(mirrored,format="PNG",exif=exif)
        normalized,w,h,_=canonical_image(mirrored.getvalue())
        self.assertEqual((w,h),(80,40))
        with Image.open(io.BytesIO(normalized)) as image:
            self.assertGreater(image.getpixel((5,20))[2],image.getpixel((5,20))[0])
        import builtins
        original_import=builtins.__import__
        def no_pillow(name,*args,**kwargs):
            if name=="PIL" or name.startswith("PIL."):
                raise ImportError("Pillow non installé")
            return original_import(name,*args,**kwargs)
        with patch("builtins.__import__",no_pillow):
            with self.assertRaisesRegex(APIError,"redressée"):
                canonical_image(data)
            self.assertEqual(canonical_image(png((1,2,3)))[1:3],(4,3))


if __name__ == "__main__":
    unittest.main()
