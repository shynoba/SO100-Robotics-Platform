# SO-100 — ROS 2 architecture

> Documented simulation topology (18 December 2026 configuration). Not a live ROS graph snapshot. The physical robot and vision integration are planned extensions, not part of this simulation launch.

![ROS 2 simulation architecture](ros2-architecture.svg)

## Data flow

Foxglove and MuJoCo run on the Mac. ROS 2 runs either on the Raspberry Pi 4 (with SSH port forwarding) or in the local Docker container. Foxglove uses its bridge on port 8765, and the Python MuJoCo client uses rosbridge on port 9090. The simulator is not itself a native ROS 2 node in this design: rosbridge represents its ROS communications.

```mermaid
flowchart LR
    subgraph MAC[MacBook Pro M3]
        F[Foxglove Studio]
        M[MuJoCo + Python client]
    end
    subgraph ROS[ROS 2 host - Raspberry Pi or Docker]
        B["/so100_foxglove"]
        R[rosbridge WebSocket]
        T(["/so100/sim/trajectory"])
        J(["/so100/sim/joint_states"])
        S(["/so100/sim/trajectory_status"])
        B -->|publishes| T
        T -->|subscribed by| R
        R -->|publishes| J
        R -->|publishes| S
        J --> B
        S --> B
    end
    F <-->|WebSocket 8765| B
    M <-->|WebSocket 9090| R
```

| Topic | ROS message | Direction | Purpose |
|---|---|---|---|
| `/so100/sim/trajectory` | `trajectory_msgs/msg/JointTrajectory` | Foxglove or ROS publisher → simulator | Joint positions and target times |
| `/so100/sim/joint_states` | `sensor_msgs/msg/JointState` | Simulator → ROS / Foxglove | Joint positions and velocities; 20 Hz target |
| `/so100/sim/trajectory_status` | `std_msgs/msg/String` | Simulator → ROS / Foxglove | Reception or rejection of trajectory |

Joint order: `base`, `shoulder`, `elbow`, `wrist`, `gripper`. Angles are expressed in radians. A status message does not establish that the physical target was reached. The current implementation is topic-based, not a ROS action server.

## Live graph in Foxglove

1. Start the existing ROS 2 launch and MuJoCo (`bash simulation/start_ros.command`).
2. Connect Foxglove Desktop via Foxglove WebSocket to `ws://127.0.0.1:8765` (the configured local or SSH-forwarded endpoint).
3. Add panel → **Topic Graph**. Inspect nodes, topics and publisher/subscriber directions.
4. Add **Raw Messages**, **Publish** and **Plot** panels for the three simulation topics.

The existing launch limits Foxglove topic exposure to `/so100/sim/.*` and client publishing to `/so100/sim/trajectory`. For a wider graph later, review the bridge's allowlists deliberately; retain restrictive command permissions.

## Capture the actual ROS graph

Run in the ROS 2 host shell, or inside the existing Docker ROS service, with the appropriate environment sourced:

```bash
bash scripts/ros2-graph-snapshot.sh > ros2-graph-snapshot.txt
```

Inspect the snapshot before committing: it may include unrelated node names or namespaces from the same ROS domain. Discovery depends on the running nodes and domain. The script does not publish commands.

## Planned extensions (not implemented by the simulation launch)

- PiVision / YOLO detection pipeline, with detection results published to a dedicated ROS topic.
- Physical STS3215 driver (five actuators including the gripper), USB/TTL interface and custom power board.
- Separate physical and simulation namespaces, explicit hardware enable/limits and fault handling.
- Trajectory execution action with progress, completion, cancellation and result; e.g. `FollowJointTrajectory` if the controller supports it.
- Per-servo current/temperature/position, estimated or calibrated torque, and power-board voltage/current diagnostics. Torque cannot be inferred accurately from current without appropriate calibration/model; simulated effort is not hardware measurement.

## References

- Existing `simulation/docs/ROS2.md` and `simulation/ros2/so100_sim.launch.xml`.
- [Foxglove Topic Graph](https://docs.foxglove.dev/docs/visualization/panels/topic-graph)
