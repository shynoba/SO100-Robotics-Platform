"""One planning request on the Pi. Keep the ROS launch process isolated."""

from pathlib import Path
import signal
import subprocess
import sys
import os

root = Path(__file__).resolve().parent
env = dict(os.environ, ROS_DOMAIN_ID="88", ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
with subprocess.Popen(
    ["ros2", "launch", str(root / "plan.launch.py")], env=env, start_new_session=True
) as launch:
    try:
        subprocess.run(
            [sys.executable, str(root / "request.py")], env=env, check=True, timeout=85
        )
    finally:
        if launch.poll() is None:
            launch.send_signal(signal.SIGINT)
            try:
                launch.wait(timeout=12)
            except subprocess.TimeoutExpired:
                os.killpg(launch.pid, signal.SIGKILL)
