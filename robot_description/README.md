# SO-100 — Robot description (visualization prototype)

**Simulation / visualization only. Do not connect this tool to a hardware command topic.**

Converted from the supplied `simulation/models/so100_cad.xml` (32 STL assets, five actuated joints, five passive gripper joints). The URDF preserves the MJCF position convention including its reference offsets; the five passive joints use the source's linear mimic coupling. The inertial parameters and angular/speed/effort limits are inherited from the simulation, not hardware calibration. The TCP site and physical constraints/dynamics are not exported. A URDF is a tree, not a closed-loop dynamics model.

## 1. Generate a local URDF (Mac)

Extract this ZIP into the existing repository root. From that root:

```bash
python3 robot_description/convert_mjcf.py --local-assets
```

This produces `robot_description/so100.local.urdf` containing absolute local `file://` URIs for all 32 STL files. They are read from the existing `simulation/models/cad_meshes/` directory. No meshes are bundled; keep them local until redistribution rights are confirmed. The portable `so100.urdf` uses future ROS package URIs (`package://so100_description/cad_meshes/...`); it needs a corresponding installed package or asset resolver before use. Do not commit the generated `*.local.urdf`.

## 2. Foxglove Desktop with the existing Raspberry Pi ROS 2 bridge

Keep the existing bridge / SSH tunnel running. Copy `robot_description/visual_joint_states.py` to the Pi using your normal SSH login, e.g. `scp robot_description/visual_joint_states.py YOUR_PI_SSH:~/` (replace YOUR_PI_SSH with the actual login). In a second Pi SSH shell:

```bash
source /opt/ros/lyrical/setup.bash
python3 ~/visual_joint_states.py --demo
```

This publishes **synthetic visualization-only** joint angles at a nominal 20 Hz on `/so100/sim/visual_joint_states` without MuJoCo, rosbridge, servo drivers or hardware commands. The existing Foxglove Bridge must allow this topic; its `/so100/sim/.*` allowlist should match it. Do not run two publishers on this output simultaneously.

Connect Foxglove Desktop to your existing `ws://127.0.0.1:8765` tunnel. In the 3D panel settings, add a URDF custom layer: Source = File path, absolute path to the generated `so100.local.urdf`; Control mode = Joint states; Joint states = `/so100/sim/visual_joint_states`. Select `base_link` as the display frame if available. If the panel requires a root TF, publish an identity `world` → `base_link` static transform on the Pi and ensure `/tf_static` is visible to the bridge. This is a fallback, not tested here.

To view existing MuJoCo measurements instead, stop the demo and run `python3 ~/visual_joint_states.py` on the Pi while the simulator is publishing. The adapter expands five source angles to ten joint positions; it does not change original telemetry or issue commands. Foxglove expects complete joint-state updates. Passive positions are calculated, not individually measured.

## 3. Offline collision study — NOT a safety gate

```bash
python3 robot_description/convert_mjcf.py --local-assets --collision-meshes --output robot_description/so100.collision.local.urdf
```

This duplicates the 32 detailed visual meshes as draft collision geometries. Dense meshes can be slow, and intended mating contacts need to be identified. No SRDF or allowed collision matrix has been generated. No collision-free workspace or safe hardware limits have been established.

Optional experimental triangle-surface audit (`numpy`, `scipy`, `vtk` required):

```bash
python3 robot_description/audit_collisions.py --pose 0 -40 55 -15 18
```

Use `--pair base_link base` to restrict the expensive scan. A reported intersection may be intended contact or a modeling error; a missing intersection is not evidence of safety (surface-only detection, no clearance or continuous trajectory checks). Initial full scan in the development environment exceeded 35 seconds after reporting a base_link/base intersection at the CAD reference pose; it was stopped. The final script is syntax-checked, not fully benchmarked or qualified. Next steps: inspect mating geometry, build simplified per-link collision shapes, measure clearance, configure MoveIt and test complete trajectories with velocity/acceleration limits. Physically calibrate the actual servos before enabling any hardware motion.

## 4. Verification

```bash
python3 robot_description/verify_kinematics.py
```

Requires NumPy and SciPy. Numerical FK comparison for 502 poses passed (see `validation.txt`). This checks equivalence to the source MJCF's *kinematic equations*, not physical accuracy, contact behavior, or MuJoCo runtime. Foxglove Desktop and ROS 2 execution are not tested in this environment.
