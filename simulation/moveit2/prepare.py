"""Build a standalone, scene-specific MoveIt 2 launch directory for the Pi."""

import argparse
import json
import shutil
import xml.etree.ElementTree as ET
from itertools import combinations
from pathlib import Path
import numpy as np
from obstacles import SIM, JOINTS, SCENES, A, B, nums, mj


def box(link, center, size, yaw=0):
    c = ET.SubElement(link, "collision")
    ET.SubElement(c, "origin", xyz=nums(center), rpy=f"0 0 {yaw}")
    ET.SubElement(ET.SubElement(c, "geometry"), "box", size=nums(size))


def fixed(robot, name, parent, xyz):
    j = ET.SubElement(robot, "joint", name=name + "_fixed", type="fixed")
    ET.SubElement(j, "parent", link=parent)
    ET.SubElement(j, "child", link=name)
    ET.SubElement(j, "origin", xyz=xyz)
    return ET.SubElement(robot, "link", name=name)


def description(i):
    robot = ET.parse(SIM.parent / "robot_description/so100.urdf").getroot()
    model = mj.MjModel.from_xml_path(str(SIM / "models/so100_cad.xml"))
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    links = {link.get("name"): link for link in robot.findall("link")}
    for link in links.values():
        for visual in link.findall("visual"):
            link.remove(visual)
    # MuJoCo stores compiled mesh vertices in principal-axis coordinates.
    # Convert back into the parent link before bounding each individual part.
    for g, k in enumerate(model.geom_dataid):
        if k < 0:
            continue
        j = model.geom_bodyid[g]
        link = links[model.body(j).name if j else "base_link"]
        first = model.mesh_vertadr[k]
        verts = model.mesh_vert[first : first + model.mesh_vertnum[k]]
        local = (
            verts @ data.geom_xmat[g].reshape(3, 3).T + data.geom_xpos[g] - data.xpos[j]
        ) @ data.xmat[j].reshape(3, 3)
        box(link, (local.max(0) + local.min(0)) / 2, np.ptp(local, axis=0))
    fixed(robot, "tool_center", "wrist", nums(model.site("tool_center").pos))
    scene = fixed(robot, "environment", "base_link", "0 0 0")
    box(scene, [0, 0, -0.01], [2, 2, 0.02])
    for p, d, yaw, _ in SCENES[i][1]:
        box(scene, np.array(p) / 1000, np.array(d) / 1000 + 0.016, np.radians(yaw))
    srdf = ET.Element("robot", name=robot.get("name"))
    arm = ET.SubElement(srdf, "group", name="arm")
    ET.SubElement(arm, "chain", base_link="base_link", tip_link="tool_center")
    hand = ET.SubElement(srdf, "group", name="hand")
    ET.SubElement(hand, "joint", name="gripper")
    layers = {"base_link": 0, "base": 1, "upper_arm": 2, "forearm": 3}
    for a, b in combinations(links, 2):
        if abs(layers.get(a, 4) - layers.get(b, 4)) <= 1:
            ET.SubElement(
                srdf,
                "disable_collisions",
                link1=a,
                link2=b,
                reason="Mechanical assembly",
            )
    ET.SubElement(
        srdf,
        "disable_collisions",
        link1="base_link",
        link2="environment",
        reason="Fixed",
    )
    return robot, srdf


def prepare(i, dest):
    dest.mkdir(exist_ok=True, parents=True)
    robot, srdf = description(i)
    for ext, tree in [("urdf", robot), ("srdf", srdf)]:
        ET.indent(tree)
        ET.ElementTree(tree).write(dest / ("so100." + ext), encoding="utf-8")
    kin = {
        "arm": dict(
            kinematics_solver="kdl_kinematics_plugin/KDLKinematicsPlugin",
            kinematics_solver_timeout=0.1,
            kinematics_solver_search_resolution=0.005,
            position_only_ik=True,
        )
    }
    limits = {
        "joint_limits": {
            n: dict(
                has_velocity_limits=True,
                max_velocity=0.5,
                has_acceleration_limits=True,
                max_acceleration=1.0,
            )
            for n in JOINTS
        }
    }
    ompl = dict(
        planning_plugins=["ompl_interface/OMPLPlanner"],
        request_adapters=[
            "default_planning_request_adapters/" + n
            for n in [
                "ResolveConstraintFrames",
                "ValidateWorkspaceBounds",
                "CheckStartStateBounds",
                "CheckStartStateCollision",
            ]
        ],
        response_adapters=[
            "default_planning_response_adapters/" + n
            for n in ["AddTimeOptimalParameterization", "ValidateSolution"]
        ],
        planner_configs={"RRTConnect": {"type": "geometric::RRTConnect", "range": 0.0}},
        arm={"planner_configs": ["RRTConnect"], "default_planner_config": "RRTConnect"},
    )
    request = dict(
        scene=i + 1,
        joints=JOINTS[:4],
        start=np.radians(A[:4]).tolist(),
        goal=np.radians(B[:4]).tolist(),
        gripper=float(np.radians(A[4])),
    )
    for name, obj in [
        ("kinematics.yaml", kin),
        ("joint_limits.yaml", limits),
        ("ompl_planning.yaml", ompl),
        ("request.json", request),
    ]:
        (dest / name).write_text(json.dumps(obj, indent=2))
    (dest / "service.txt").write_text(f"/so100/scene_{i+1}/plan_kinematic_path")
    for f in ("plan.launch.py", "request.py", "run_pi.py"):
        shutil.copyfile(Path(__file__).with_name(f), dest / f)
    print(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=int, choices=range(1, 5), default=2)
    args = parser.parse_args()
    prepare(args.scene - 1, SIM / "recordings" / f"so100_scene_{args.scene}")
