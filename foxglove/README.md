# SO-100 | Foxglove Control Center

Import `SO100_Control_Center.json` via Layouts → Import from file in Foxglove Desktop. Connect using Foxglove WebSocket `ws://127.0.0.1:8765` with the existing bridge / SSH forwarding or Docker running. Start the existing MuJoCo simulator with `bash simulation/start_ros.command` from the robot repository.

The first tab includes the ROS topic graph, command presets, editable trajectory, acknowledgment, raw joint states and plots of position and velocity. Demo is the existing 6-second simulation sequence; Home is a new 3-second command to the reference pose, NOT an emergency stop. No messages are sent on import. Commands target simulation only.

The second tab uses the existing SO100_Telemetrie_ROS2.patch (if not already applied):
- `/so100/sim/joint_states.effort[0..4]`: simulated effort N·m; not real servo torque measurements.
- `/so100/sim/tracking_error_deg.data[0..4]`: joint errors in degrees.
- `/so100/sim/timing.data[0]`: planned s; `[1]`: elapsed s; `[2]`: estimated bridge sample Hz; `[3]`: last completed duration in s (not present until completion).

Third tab reserves a 3D panel and hardware roadmap. No TF/URDF/SceneUpdate data is currently provided by the simulation bridge. The actual MuJoCo rendering remains in its own window. Real current, voltage, temperatures and camera require publishers; no fictitious fields are configured.

The primary file uses the desktop mosaic / savedProps export structure. If import fails, try the declarative JSON (Foxglove SDK Layout schema v1; desktop compatibility not verified). If a panel config or ROS 2 schema name is not recognized, select its type and topic from the app. For Publish select the advertised JointTrajectory schema (may be displayed as trajectory_msgs/JointTrajectory). The bridge must allow client publishing and advertise a live connection graph. Topic graph shows ROS nodes, not external WebSocket client processes as separate nodes.

Validation: JSON syntax, layout tree references and trajectory message shape checked locally. Neither a running Foxglove desktop nor a ROS 2 stack was available for end-to-end testing. Panel placement and rendering remain to be verified in the target application.
