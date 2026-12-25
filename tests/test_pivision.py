"""Portable bundle contract, no weights or Pi required."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "vision/vision_lab"))
sys.path.insert(0, str(ROOT / "vision/pivision/PiVision8"))
from bundle import load_bundle
from pivision_export import PROFILES, package


class BundleTests(unittest.TestCase):
    def setUp(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML required for model metadata")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        source = self.root / "source"
        for w, h in PROFILES:
            folder = source / str(w)
            folder.mkdir(parents=True)
            meta = dict(names={0: "cube"}, imgsz=[h, w], task="detect", batch=1, end2end=False)
            (folder / "metadata.yaml").write_text(yaml.safe_dump(meta))
            for filename in ("model.ncnn.param", "model.ncnn.bin", "private.jpg", "settings.json"):
                (folder / filename).write_text("fixture")
        self.path = self.root / "model.zip"
        package(source, self.path, "abc")

    def test_roundtrip(self):
        with ZipFile(self.path) as z:
            self.assertEqual(len(z.namelist()), 10)
            self.assertEqual(json.loads(z.read("pivision.json"))["names"], {"0": "cube"})
        self.assertEqual(set(load_bundle(self.path, self.root)), {"256", "288", "320"})

    def test_reject_modified_weights(self):
        with ZipFile(self.path) as z, ZipFile(self.root / "bad.zip", "w") as out:
            for name in z.namelist():
                out.writestr(name, b"changed" if name.endswith(".bin") else z.read(name))
        with self.assertRaisesRegex(ValueError, "Empreinte"):
            load_bundle(self.root / "bad.zip", self.root)

    def test_reject_extra_path(self):
        with ZipFile(self.path, "a") as z:
            z.writestr("../unexpected", "extra")
        with self.assertRaises(ValueError):
            load_bundle(self.path, self.root)
