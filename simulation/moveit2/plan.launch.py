from pathlib import Path
import json
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    cfg = Path(__file__).resolve().parent

    def read(name):
        return (cfg / name).read_text()

    params = {
        "robot_description": ParameterValue(read("so100.urdf"), value_type=str),
        "robot_description_semantic": ParameterValue(
            read("so100.srdf"), value_type=str
        ),
        "robot_description_kinematics": json.loads(read("kinematics.yaml")),
        "robot_description_planning": json.loads(read("joint_limits.yaml")),
        "planning_pipelines": ["ompl"],
        "default_planning_pipeline": "ompl",
        "ompl": json.loads(read("ompl_planning.yaml")),
        "allow_trajectory_execution": False,
        "moveit_manage_controllers": False,
        "publish_robot_description": True,
        "publish_robot_description_semantic": True,
    }
    return LaunchDescription(
        [
            Node(
                package="moveit_ros_move_group",
                executable="move_group",
                output="screen",
                parameters=[params],
                remappings=[
                    ("/plan_kinematic_path", read("service.txt").strip()),
                    ("/joint_states", "/so100_test/joint_states"),
                ],
            )
        ]
    )
