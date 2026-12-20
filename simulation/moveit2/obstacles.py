"""SO-100 • simulation only. Run with python3 obstacles.py or --check.
Independent local motion search in MuJoCo, no hardware or ROS connections.
Scene coordinates and dimensions below are in millimetres. Joint values in degrees.
"""

import argparse
import math
import sys
import time
from pathlib import Path
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))
from so100_sim.control import JOINTS, HOME, LIMITS, SPEED  # noqa: E402

# Each object is (centre xyz, full dimensions xyz, rotation around Z, colour).
AMBER = "0.96 0.41 0.08 1"
PINK = "0.87 0.17 0.35 1"
VIOLET = "0.55 0.34 0.87 1"
SCENES = [
    ("Cube", [((0, -205, 80), (160, 160, 160), 0, AMBER)]),
    (
        "Escalier",
        [
            ((x, -182, h / 2), (48, 88, h), 0, c)
            for x, h, c in [(-48, 105, AMBER), (0, 155, PINK), (48, 192, VIOLET)]
        ],
    ),
    (
        "Marteau en T",
        [
            ((0, -192, 81), (40, 60, 162), 0, AMBER),
            ((0, -192, 176), (146, 58, 28), 12, PINK),
        ],
    ),
    (
        "Mur en zigzag",
        [
            ((-32, -179, 100), (24, 105, 200), -35, VIOLET),
            ((28, -179, 100), (24, 105, 200), 35, AMBER),
        ],
    ),
]
A = np.array([-62.0, -36.0, 59.0, -15.0, 18.0])
B = np.array([62.0, -36.0, 59.0, -15.0, 18.0])
DURATION = 5.5
MARGIN = 0.010


def nums(v):
    return " ".join(map(str, v))


def model_for(index):
    source = SIM / "models/so100_cad.xml"
    root = ET.parse(source).getroot()
    for mesh in root.findall("asset/mesh"):
        mesh.set("file", str(source.parent / mesh.get("file")))
    world = root.find("worldbody")
    # Category 1 is the floor and scenery. Layers 0..4 are fixed base,
    # rotating base, upper arm, forearm and complete wrist assembly.
    # Mask adjacent CAD pieces and internal contacts in the parallel jaws.
    for body in world.iter():
        if body.tag not in ("body", "worldbody"):
            continue
        layer = {"worldbody": 0, "base": 1, "upper_arm": 2, "forearm": 3}.get(
            body.get("name", body.tag), 4
        )
        for geom in body.findall("geom"):
            if geom.get("name") == "floor":
                continue
            geom.set("contype", str(2 << layer))
            geom.set(
                "conaffinity",
                str((1 if layer else 0) + sum(2 << j for j in range(layer - 1))),
            )
    floor = world.find("geom[@name='floor']")
    floor.set("conaffinity", "0")
    floor.set("contype", "1")
    for i, (p, d, yaw, color) in enumerate(SCENES[index][1]):
        ET.SubElement(
            world,
            "geom",
            name=f"block_{i}",
            type="box",
            pos=nums(np.array(p) / 1000),
            size=nums(np.array(d) / 2000),
            euler=f"0 0 {yaw}",
            rgba=color,
            contype="1",
            conaffinity="0",
            margin=str(MARGIN),
            gap=str(MARGIN),
        )
    return mj.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))


def pose(m, d, q):
    d.qpos[:] = m.qpos0
    d.qpos[:4] = np.radians(q[:4])
    mj.mj_fwdPosition(m, d)
    return d.site("tool_center").xpos.copy()


def path(u, offset):
    # Quintic base rotation. Smooth coordinated detour around the midpoint.
    s = u * u * u * (10 + u * (-15 + 6 * u))
    return A + (B - A) * s + offset * math.sin(math.pi * u) ** 2


def collision(d, margin):
    return d.ncon and np.min(d.contact.dist) < margin


def physics(m, command, duration):
    d = mj.MjData(m)
    d.qpos[:4] = np.radians(A[:4])
    dt = m.opt.timestep
    frames = []
    for k in range(round((duration + 1.6) / dt) + 1):
        target = command(k * dt - 0.8)
        d.ctrl[:] = np.radians(target)
        mj.mj_step(m, d)
        if collision(d, 0.003) or not np.isfinite(d.qpos).all():
            return None
        if k % 5 == 0:
            frames.append((d.qpos.copy(), target))
    if max(abs(np.degrees(d.qpos[:4]) - B[:4])) > 2:
        return None
    return tuple(np.array(x) for x in zip(*frames))


def validate_plan(plan, i):
    if plan["scene"] != i + 1 or plan["joints"] != list(JOINTS[:4]):
        raise ValueError("Scène ou articulations incompatibles")
    times = np.asarray(plan["time_s"], float)
    q = np.degrees(np.asarray(plan["positions_rad"], float))
    if (
        times.ndim != 1
        or not 2 <= len(times) <= 10000
        or q.shape != (len(times), 4)
        or not np.isfinite(times).all()
        or not np.isfinite(q).all()
        or times[0] != 0
        or times[-1] > 120
        or np.any(np.diff(times) <= 0)
    ):
        raise ValueError("Points ou chronologie invalides")
    q = np.column_stack((q, np.full(len(times), A[4])))
    lo, hi = np.array(LIMITS).T
    if (
        np.any(q < lo - 1e-6)
        or np.any(q > hi + 1e-6)
        or np.any(abs(np.diff(q, axis=0)) > np.diff(times)[:, None] * SPEED + 1e-5)
        or np.max(abs(q[[0, -1]] - [A, B])) > 0.12
    ):
        raise ValueError("Limites, vitesse ou extrémités invalides")
    return times, q


def solve(i, plan=None):
    m = model_for(i)
    if list(JOINTS) != [m.joint(j).name for j in range(5)] or not np.allclose(
        m.qpos0[:5], np.radians(HOME)
    ):
        raise ValueError("Modèle CAO incompatible")
    d = mj.MjData(m)
    direct = []
    hits = []
    for u in np.linspace(0, 1, 161):
        direct.append(pose(m, d, A + (B - A) * u))
        if collision(d, 0.0):
            hits.append(u)
    if not hits or min(hits) == 0 or max(hits) == 1:
        raise ValueError(
            f"{SCENES[i][0]} : départ ou arrivée bloqués, ou trajet direct libre : {hits[:3]}"
        )
    if plan is not None:
        times, positions = validate_plan(plan, i)

        def command(t):
            return np.array([np.interp(t, times, col) for col in positions.T])

        trail = []
        for t in np.arange(0, times[-1], m.opt.timestep):
            trail.append(pose(m, d, command(t)))
            if collision(d, 0.003):
                raise ValueError(f"Collision sur le plan à {t:.3f} s")
        result = physics(m, command, times[-1])
        if result is None:
            raise ValueError("Échec du suivi dynamique du plan MoveIt")
        return (
            m,
            *result,
            np.array(direct),
            np.array(trail)[:: max(1, len(trail) // 260)],
        )
    # Rank candidate offsets by joint excursion. Verify every retained
    # trajectory in the dynamic simulator before showing it.
    candidates = [
        np.array([0.0, a, b, c, 0.0])
        for a in (0, -8, 8, 16, -16, 24, -24)
        for b in (0, 8, 16, 24, 32, 40, -8, -16)
        for c in (0, 10, 20, 30, -10, -20, 40)
    ]
    samples = np.linspace(0, 1, 261)
    lo, hi = np.array(LIMITS).T
    for attempt, v in enumerate(sorted(candidates, key=lambda v: float(v @ v)), 1):
        if np.any(A + v < lo) or np.any(A + v > hi):
            continue
        if np.any((abs(B - A) * 1.875 + abs(v) * math.pi) / DURATION > np.array(SPEED)):
            continue
        for u in (0.5, 0.42, 0.58, *samples):
            pose(m, d, path(u, v))
            if collision(d, MARGIN - 1e-6):
                break
        else:
            frames = physics(
                m, lambda t: path(np.clip(t / DURATION, 0, 1), v), DURATION
            )
            if frames is not None:
                trail = np.array([pose(m, d, path(u, v)) for u in samples])
                print(
                    f"{i+1} · {SCENES[i][0]} | direct bloqué | {attempt} essais | détour {v[1:4]}° | simulation sans contact obstacle",
                    flush=True,
                )
                return m, *frames, np.array(direct), trail
    raise RuntimeError(f"{SCENES[i][0]} : aucun détour validé.")


def mark(s, kind, pos, size, color, rotation=None):
    if s.ngeom >= s.maxgeom:
        return
    g = s.geoms[s.ngeom]
    mj.mjv_initGeom(
        g,
        kind,
        np.array(size, float),
        np.array(pos, float),
        np.eye(3).ravel() if rotation is None else rotation,
        np.array(color, np.float32),
    )
    s.ngeom += 1


def overlay(s, i, direct, trail, lines):
    s.ngeom = 0
    for p, d, yaw, color in SCENES[i][1]:
        a = math.radians(yaw)
        c, b = math.cos(a), math.sin(a)
        mark(
            s,
            mj.mjtGeom.mjGEOM_BOX,
            np.array(p) / 1000,
            np.array(d) / 2000,
            list(map(float, color.split())),
            np.array([c, -b, 0, b, c, 0, 0, 0, 1.0]),
        )
    if lines:
        for path_, step, color in [
            (direct, 5, [1, 0.10, 0.08, 0.95]),
            (trail, 2, [0.10, 0.95, 0.66, 0.85]),
        ]:
            for p in path_[::step]:
                mark(s, mj.mjtGeom.mjGEOM_SPHERE, p, [0.0022] * 3, color)
    for p, color in [
        (trail[0], [0.28, 0.72, 1.0, 1]),
        (trail[-1], [0.12, 0.98, 0.46, 1]),
    ]:
        mark(s, mj.mjtGeom.mjGEOM_SPHERE, p, [0.007] * 3, color)


def show(results, index):
    from queue import SimpleQueue
    import mujoco.viewer as viewer

    keys = SimpleQueue()
    # Playback uses the same CAD and the stored dynamic states. Render the
    # selected scenery separately so scene changes do not reopen the window.
    m = mj.MjModel.from_xml_path(str(SIM / "models/so100_cad.xml"))
    d = mj.MjData(m)
    print(
        "1–4 scène | R rejouer | P pause | T traces | V caméra | S ralenti", flush=True
    )
    with viewer.launch_passive(
        m, d, key_callback=keys.put, show_left_ui=False, show_right_ui=False
    ) as view:
        view.cam.lookat[:] = [0, -0.071, 0.153]
        view.cam.distance = 0.82
        view.cam.azimuth = 127.0
        view.cam.elevation = -27.0
        trace = True
        paused = False
        slow = False
        top = False
        step = m.opt.timestep * 5
        t = 0.0
        last = time.monotonic()
        while view.is_running():
            now = time.monotonic()
            if not paused:
                t += min(0.08, now - last) * (0.32 if slow else 1.0)
            last = now
            while not keys.empty():
                k = keys.get()
                if 49 <= k <= 52:
                    index = k - 49
                    t = 0.0
                    paused = False
                    print(SCENES[index][0], flush=True)
                if k == 82:
                    t = 0.0
                    paused = False
                if k == 80:
                    paused = not paused
                if k == 84:
                    trace = not trace
                if k == 83:
                    slow = not slow
                if k == 86:
                    top = not top
                    view.cam.azimuth = 90.0 if top else 127.0
                    view.cam.elevation = -89.0 if top else -27.0
            frames, direct, trail = results[index]
            with view.lock():
                d.qpos[:] = frames[min(len(frames) - 1, int(t / step))]
                mj.mj_forward(m, d)
                overlay(view.user_scn, index, direct, trail, trace)
            view.sync()
            time.sleep(max(0.001, 1 / 60 - (time.monotonic() - now)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument("--scene", type=int, choices=range(1, 5), default=1)
    args = p.parse_args()
    results = []
    for i in range(len(SCENES)):
        model, frames, _, direct, trail = solve(i)
        results.append((frames, direct, trail))
        if args.check:
            s = mj.MjvScene(model, maxgeom=512)
            overlay(s, i, direct, trail, True)
            assert s.ngeom > 150
    if not args.check:
        show(results, args.scene - 1)
