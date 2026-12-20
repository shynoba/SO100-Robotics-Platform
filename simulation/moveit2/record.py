"""Export a standalone, world-space Foxglove replay with simulated telemetry."""

import argparse
import json
import time
from pathlib import Path
import numpy as np
from mcap.writer import Writer
import obstacles as sim

mj = sim.mj


def js(v):
    return json.dumps(
        v, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def kind(x):
    if isinstance(x, dict):
        return dict(type="object", properties={k: kind(v) for k, v in x.items()})
    if isinstance(x, list):
        return dict(
            type="array",
            items=(
                kind(x[0])
                if x
                else dict(type="object", properties={"id": {"type": "string"}})
            ),
        )
    return dict(
        type=(
            "boolean"
            if isinstance(x, bool)
            else "string" if isinstance(x, str) else "number"
        )
    )


def v(p):
    return dict(zip("xyz", [round(float(x), 6) for x in p]))


def quat(q):
    return dict(zip("wxyz", [round(float(x), 8) for x in q]))


def stamp(t):
    return dict(zip(("sec", "nsec"), divmod(t, 10**9)))


def pose(p=(0, 0, 0), yaw=0):
    a = np.deg2rad(yaw) / 2
    return dict(position=v(p), orientation=quat([np.cos(a), 0, 0, np.sin(a)]))


def col(r, g, b, a=1):
    return dict(r=r, g=g, b=b, a=a)


def entity(t, name, frame="world"):
    return dict(
        timestamp=stamp(t),
        id=name,
        frame_id=frame,
        lifetime=stamp(0),
        frame_locked=True,
        metadata=[],
        arrows=[],
        cubes=[],
        spheres=[],
        cylinders=[],
        lines=[],
        triangles=[],
        texts=[],
        models=[],
    )


def update(*es):
    return dict(deletions=[], entities=list(es))


def line(points, color, th=2, typ=0):
    return dict(
        type=typ,
        pose=pose(),
        thickness=th,
        scale_invariant=True,
        points=[v(p) for p in points],
        color=color,
        colors=[],
        indices=[],
    )


def cube(center, dims, color, angle=0):
    return dict(pose=pose(center, angle), size=v(dims), color=color)


def mesh_scene(m, t):
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    es = {}
    for g in range(m.ngeom):
        k = m.geom_dataid[g]
        if k < 0:
            continue
        j = m.geom_bodyid[g]
        frame = m.body(j).name if j else "world"
        if j not in es:
            es[j] = entity(t, "SO100 / " + frame, frame)
        a = m.mesh_vertadr[k]
        vert = (
            m.mesh_vert[a : a + m.mesh_vertnum[k]] @ d.geom_xmat[g].reshape(3, 3).T
            + d.geom_xpos[g]
            - d.xpos[j]
        )
        a = m.mesh_faceadr[k]
        f = m.mesh_face[a : a + m.mesh_facenum[k]]
        grid = 0.0021
        while True:
            _, ix, inv = np.unique(
                (vert / grid).round().astype(int),
                axis=0,
                return_index=True,
                return_inverse=True,
            )
            idx = inv.ravel()[f]
            idx = idx[
                (idx[:, 0] != idx[:, 1])
                & (idx[:, 1] != idx[:, 2])
                & (idx[:, 2] != idx[:, 0])
            ]
            _, u = np.unique(np.sort(idx, axis=1), axis=0, return_index=True)
            idx = idx[u]
            if len(idx) < 680:
                break
            grid *= 1.24
        weights = np.bincount(inv.ravel())
        coords = np.stack(
            [np.bincount(inv.ravel(), weights=vert[:, n]) / weights for n in range(3)],
            axis=1,
        )
        color = (
            col(0.21, 0.26, 0.34) if m.geom_rgba[g, 2] < 0.4 else col(0.13, 0.56, 0.99)
        )
        es[j]["triangles"].append(
            dict(
                pose=pose(),
                points=[v(p) for p in coords],
                indices=idx.ravel().tolist(),
                colors=[],
                color=color,
            )
        )
    return update(*es.values())


def scene(i, t, direct, trail):
    name, boxes = sim.SCENES[i]
    e = entity(t, "Parcours")
    e["cubes"].append(
        cube([0, -0.07, -0.009], [0.68, 0.64, 0.016], col(0.13, 0.18, 0.25))
    )
    for p, d, yaw, c in boxes:
        e["cubes"].append(
            cube(
                np.array(p) / 1000, np.array(d) / 1000, col(*map(float, c.split())), yaw
            )
        )
    for j in range(-6, 7):
        for endpoints in [
            ((j * 0.05, -0.37, 0), (j * 0.05, 0.23, 0)),
            ((-0.32, j * 0.05 - 0.07, 0), (0.32, j * 0.05 - 0.07, 0)),
        ]:
            e["lines"].append(line(endpoints, col(0.34, 0.46, 0.58, 0.48), 1))
    for p, c in zip([trail[0], trail[-1]], [col(0.45, 0.78, 1), col(0.28, 1, 0.65)]):
        e["spheres"].append(dict(pose=pose(p), size=v([0.014] * 3), color=c))
    e["texts"].append(
        dict(
            pose=pose([0, 0.18, 0.31]),
            billboard=True,
            font_size=16.0,
            scale_invariant=True,
            color=col(0.84, 0.9, 1),
            text="SO-100   /   " + name.upper(),
        )
    )
    a = entity(t, "Trajet bloqué")
    for n in range(0, len(direct) - 2, 5):
        a["lines"].append(line(direct[n : n + 3], col(1, 0.2, 0.26), 3))
    b = entity(t, "Détour prévu")
    b["lines"].append(line(trail, col(0.16, 0.94, 0.66), 3))
    return update(e), update(a, b)


def new_trail(t, pts):
    e = entity(t, "Pince simulée")
    e["spheres"].append(
        dict(pose=pose(pts[-1]), size=v([0.009] * 3), color=col(1, 0.92, 0.35))
    )
    if len(pts) > 1:
        e["lines"].append(line(pts, col(1, 0.86, 0.25), 2))
    return update(e)


def export(writer, plan):
    def channel(name, topic, sample):
        schema = writer.register_schema(name, "jsonschema", js(kind(sample)))
        return writer.register_channel(topic, "json", schema)

    start = t0 = time.time_ns()
    robot = None
    view = telemetry = None
    nview = nstate = 0
    for i in ([plan["scene"] - 1] if plan is not None else [1, 0, 2, 3]):
        if i not in range(4):
            raise ValueError("Unknown scene")
        m, frames, targets, direct, trail = sim.solve(i, plan)
        d = mj.MjData(m)
        if robot is None:
            robot = mesh_scene(m, start)
        obstacles = [g for g in range(m.ngeom) if m.geom(g).name.startswith("block_")]
        moving = [g for g in range(m.ngeom) if m.geom_bodyid[g] > 0]
        distances = []

        env, paths = scene(i, t0, direct, trail)
        trace = []
        velocities = np.gradient(np.degrees(frames[:, :5]), 0.01, axis=0)
        for n in range((len(frames) + 1) // 2 + 4):
            k = min(n * 2, len(frames) - 1)
            t = t0 + n * 20000000
            d.qpos[:] = frames[k]
            mj.mj_forward(m, d)
            xyz = d.site("tool_center").xpos.copy()
            if n % 2 == 0:
                trace.append(xyz)
                marker = new_trail(
                    t, trace[::2] + [xyz] if len(trace) % 2 == 0 else trace[::2]
                )
                entities = env["entities"] + paths["entities"] + marker["entities"]
                for e in robot["entities"]:
                    j = m.body(e["frame_id"]).id if e["frame_id"] != "world" else 0
                    for tri in e["triangles"]:
                        tri["pose"] = dict(
                            position=v(d.xpos[j]), orientation=quat(d.xquat[j])
                        )
                    entities.append(dict(e, frame_id="world"))
                for e in entities:
                    e["timestamp"] = stamp(t)
                    e["frame_locked"] = False
                if not view:
                    union = entity(0, "schema")
                    for e in entities:
                        for key, val in e.items():
                            if isinstance(val, list) and val:
                                union[key] = val[:1]
                    union["lines"][0]["indices"] = [0]
                    union["lines"][0]["colors"] = [col(0, 0, 0)]
                    union["triangles"][0]["colors"] = [col(0, 0, 0)]
                    union["metadata"] = [dict(key="", value="")]
                    view = channel("foxglove.SceneUpdate", "/so100/view", update(union))
                writer.add_message(view, t, js(update(*entities)), t, nview)
                nview += 1
            dist = (
                min(
                    mj.mj_geomDistance(m, d, g, b, 1.0, None)
                    for g in moving
                    for b in obstacles
                )
                * 1000
            )
            distances.append(dist)
            target = targets[k]
            angles = np.degrees(d.qpos[:5])
            state = dict(
                scene=sim.SCENES[i][0],
                time_s=n * 0.02,
                clearance_mm=round(dist, 3),
                height_mm=round(xyz[2] * 1000, 3),
                x_mm=round(xyz[0] * 1000, 3),
                y_mm=round(xyz[1] * 1000, 3),
                max_error_deg=round(max(abs(target - angles)), 4),
            )
            for j, name in enumerate(sim.JOINTS):
                for suffix, val in [
                    ("target_deg", target[j]),
                    ("position_deg", angles[j]),
                    ("error_deg", target[j] - angles[j]),
                    ("velocity_deg_s", velocities[k, j]),
                ]:
                    state[name + "_" + suffix] = round(float(val), 5)
            state["planner"] = "MoveIt 2 / OMPL" if plan else "Local"
            if not telemetry:
                telemetry = channel("so100.Telemetry", "/so100/sim/state", state)
            writer.add_message(telemetry, t, js(state), t, nstate)
            nstate += 1
        if min(distances) <= 0:
            raise ValueError("Contact obstacle")
        print(f"Minimum sampled distance {min(distances):.2f} mm", flush=True)
        t0 = t + 20000000


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text()) if args.plan else None
    out = (
        sim.SIM
        / "recordings"
        / ("SO100_MoveIt.mcap" if args.plan else "SO100_Studio.mcap")
    )
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_suffix(".partial")
    try:
        with tmp.open("wb") as f:
            writer = Writer(f, chunk_size=16000000)
            writer.start()
            export(writer, plan)
            writer.finish()
        tmp.replace(out)
    finally:
        tmp.unlink(missing_ok=True)
    print(out)
