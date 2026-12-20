"""Request a plan only. No controller or execution action."""

import rclpy
from moveit_msgs.srv import GetMotionPlan
from moveit_msgs.msg import Constraints, JointConstraint, MoveItErrorCodes
from pathlib import Path
import json


def main():
    config = json.loads(Path(__file__).with_name("request.json").read_text())
    names = config["joints"]
    angles = config["start"]
    node = rclpy.create_node("so100_test_plan")
    client = node.create_client(
        GetMotionPlan, Path(__file__).with_name("service.txt").read_text().strip()
    )
    if not client.wait_for_service(timeout_sec=45.0):
        raise SystemExit(
            "Service absent. Vérifier les logs de move_group et ROS_DOMAIN_ID."
        )
    req = GetMotionPlan.Request()
    p = req.motion_plan_request
    p.group_name = "arm"
    p.pipeline_id = "ompl"
    p.allowed_planning_time = 5.0
    p.num_planning_attempts = 3
    p.max_velocity_scaling_factor = 0.75
    p.max_acceleration_scaling_factor = 0.75
    js = p.start_state.joint_state
    js.name = names + ["gripper"]
    js.position = angles + [config["gripper"]]
    goal = Constraints()
    for name, value in zip(names, config["goal"]):
        goal.joint_constraints.append(
            JointConstraint(
                joint_name=name,
                position=value,
                tolerance_above=0.001,
                tolerance_below=0.001,
                weight=1.0,
            )
        )
    p.goal_constraints = [goal]
    future = client.call_async(req)
    rclpy.spin_until_future_complete(node, future, timeout_sec=25.0)
    if not future.done():
        raise SystemExit("Délai de planification dépassé.")
    response = future.result().motion_plan_response
    traj = response.trajectory.joint_trajectory
    if response.error_code.val != MoveItErrorCodes.SUCCESS or len(traj.points) < 2:
        raise SystemExit(
            f"Plan refusé ou vide. Code MoveIt {response.error_code.val}. Voir move_group."
        )
    if set(traj.joint_names) != set(names):
        raise SystemExit("Articulations inattendues.")
    order = [traj.joint_names.index(n) for n in names]
    points = [[float(pt.positions[j]) for j in order] for pt in traj.points]
    times = [
        pt.time_from_start.sec + pt.time_from_start.nanosec * 1e-9 for pt in traj.points
    ]
    if any(abs(q - g) > 0.002 for q, g in zip(points[-1], config["goal"])):
        raise SystemExit("Cible non atteinte")
    out = Path(__file__).with_name("plan.json")
    out.write_text(
        json.dumps(
            dict(
                scene=config["scene"], joints=names, time_s=times, positions_rad=points
            ),
            allow_nan=False,
        )
    )
    print(f"{out} · {len(points)} points · {times[-1]:.3f} s · aucune exécution")


rclpy.init()
try:
    main()
finally:
    rclpy.shutdown()
