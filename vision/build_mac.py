"""Package an explicit list of Vision Lab sources, excluding local project data."""
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
LAB = HERE / "vision_lab"
ZIP = HERE / "SO100-Vision-Lab-Mac.zip"
FILES = """
README.md API.md VALIDATION.md Install-YOLO.command Start.command
requirements-tested.txt requirements.txt server.py worker.py pivision_export.py
static/app.js static/index.html static/styles.css static/theme.js
pi/companion.py pi/infer.py pi/test_companion.py tests/test_backend.py tests/test_pi_bridge.py
""".split()


def main(check):
    paths = {"SO100-Vision-Lab/" + name: LAB / name for name in FILES}
    with ZipFile(ZIP, "r" if check else "w") as archive:
        if check:
            if sorted(archive.namelist()) != sorted(paths):
                sys.exit("Unexpected files in Mac ZIP")
            for key, path in paths.items():
                if archive.read(key) != path.read_bytes():
                    sys.exit(f"Rebuild Mac ZIP with python vision/build_mac.py ({key})")
        else:
            for key, path in paths.items():
                info = ZipInfo(key)
                info.create_system = 3
                info.external_attr = (0o100755 if key.endswith(".command") else 0o100644) << 16
                archive.writestr(info, path.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    main("--check" in sys.argv)
