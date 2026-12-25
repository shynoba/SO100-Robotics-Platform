# SO-100 Robotics Platform

[![Engineering status](https://img.shields.io/badge/status-preliminary-lightgrey)](ROADMAP.md)
[![ORCID](https://img.shields.io/badge/ORCID-0009--0002--5741--6472-A6CE39)](https://orcid.org/0009-0002-5741-6472)
[![Hardware License: CERN-OHL-S-2.0](https://img.shields.io/badge/Hardware%20License-CERN--OHL--S--2.0-blue.svg)](hardware/LICENSE)

**Independent robotics engineering project — Benjamin Piras** · [Portfolio](https://benjaminpiras.com/) · [ORCID](https://orcid.org/0009-0002-5741-6472)

A development platform derived from the SO-100 manipulator, combining custom power distribution electronics, embedded supervision, ROS 2, computer vision and a structured verification process. This repository initially contains engineering documentation, not a fully operational robot or a validated safety system.

**Development baseline:** preliminary engineering documentation and imported hardware/vision sources. Physical validation and missing dependencies remain open.

![Proposed system architecture](architecture/SYS-002.svg)


## PiVision · computer vision

[**Download Vision Lab for Mac (ZIP)**](https://raw.githubusercontent.com/shynoba/SO100-Robotics-Platform/main/vision/SO100-Vision-Lab-Mac.zip) · [Mac → Raspberry Pi guide (FR)](vision/README.md) · [Measurements and method](vision/benchmarks/README.md)

Annotate images and train YOLO26n locally on a Mac. The **PiVision 8** export produces three NCNN profiles for the existing Raspberry Pi 4 runtime. The Mac workflow runs independently of the robot. The kit includes source and setup scripts. Training dependencies and initial weights download separately.

[![PiVision throughput and median delay on Raspberry Pi 4](vision/benchmarks/performance.svg)](vision/benchmarks/README.md)

[![Table I. PiVision inference, median and 95th percentile latency, and throughput on Raspberry Pi 4](vision/benchmarks/table.svg)](vision/benchmarks/README.md)

V7 delivered **18.22 results/s** in its longest fixed-settings segment. V6 at 256 px had the lowest median delay (**68 ms**). V8 returned **16.67 results/s** and displayed **14.87/s** with age filtering. These historical runs used different input settings. Recheck accuracy and latency on the Pi for each new model.

## MoveIt 2 obstacle planning

[Run the simulation and plan on Raspberry Pi](simulation/moveit2/README.md) · [Foxglove Studio layout](foxglove/SO100_Studio.json)

Explore stairs, a cube, a T-shaped obstacle and a zigzag wall with the five-servo CAD model. Generate an offline MuJoCo demo or request a joint trajectory from MoveIt 2 on ROS 2 Lyrical. Compare the blocked path, planned detour and simulated tool motion in Foxglove. Both workflows require local CAD meshes. Hardware execution is disabled.

## ROS 2 Architecture & Control Center

The robotic platform integrates ROS 2, MuJoCo simulation
and Foxglove for distributed control, visualization
and real-time telemetry monitoring.

![ROS 2 Architecture](docs/ros2-architecture.svg)

### Foxglove Control Center

- Live ROS 2 topic graph
- Joint trajectory commands
- Joint position and velocity monitoring
- Simulated actuator torque
- Tracking error and execution timing
- Hardware telemetry integration (planned)

[Download the Foxglove layout](foxglove/SO100_Control_Center.json)

[Architecture documentation](docs/ROS2_ARCHITECTURE.md)


## Engineering documents

| Reference | Deliverable | Status |
| --- | --- | --- |
| SYS-001 | [Functional specification (PDF)](docs/SO100_Cahier_des_charges.pdf) · [LaTeX](docs/SO100_Cahier_des_charges.tex) | Draft |
| SYS-002 | [System architecture](architecture/SYS-002.svg) · [PDF](architecture/SYS-002.pdf) | Proposed |
| SYS-003 | [Interface specification](architecture/SYS-003_Interfaces.md) | Proposed |
| SYS-004 | [Requirements traceability](validation/SYS-004_Tracabilite.csv) | Draft |
| SAF-001 | [Safety engineering report (PDF)](docs/SO100_Rapport_Academique.pdf) · [LaTeX](docs/SO100_Rapport_Academique.tex) | Preliminary risk study |
| SAF-002 | [FMEA register](validation/SAF-002_AMDEC.csv) | Estimated ratings |
| SAF-003 | [Fault tree](architecture/SAF-003.svg) · [PDF](architecture/SAF-003.pdf) | Qualitative |
| VAL-001 | [Verification plan](validation/VAL-001_Plan.md) · [Test register](validation/VAL-001_Essais.csv) | Tests pending |
| HW-001 | [Electrical sizing note](hardware/HW-001_Dimensionnement.md) | Preliminary |
| MTH-001 | [Kinematic model notes](kinematics/MTH-001_Modele.md) | Generic model only |
| SW-001 | [Software architecture](software/SW-001_Architecture.md) | Proposed |
| VIS-001 | [Vision benchmark protocol](vision/VIS-001_Benchmark.md) | Proposed |

## Repository structure

```text
architecture/     System diagrams, interfaces and fault trees
docs/            Academic reports and LaTeX sources
hardware/        PCB sources, fabrication files and verification evidence
mechanical/      STL print files; editable CAD pending
firmware/        Embedded controller sources (pending)
ros2_ws/         ROS 2 workspace (pending)
software/        Software architecture
kinematics/      Mathematical notes and a generic 2R example
vision/          PiVision8, Vision Lab and benchmark methodology
validation/      FMEA, requirement traceability and test register
experiments/     Experiment records and reviewed evidence
scripts/         Repository integrity checks
tests/           Software tests
```

## Local checks

Python 3 only; no robot, hardware connection or ROS installation is required:

```bash
python3scripts/check_repository.py
python3kinematics/example_2r.py
python3 -m unittest discover -s tests -v
```

These checks validate repository consistency and a pedagogical two-joint mathematical example; they are **not** tests of the real SO-100 or its safety functions.

## Development and publication

- [Roadmap and status](ROADMAP.md)
- [Installation on a local Mac and GitHub publishing (French)](GETTING_STARTED_FR.md)
- [Contribution and validation rules](CONTRIBUTING.md)
- [Change history](CHANGELOG.md)
- [Licensing and release checklist](RIGHTS_AND_RELEASE.md)
- [Citation metadata](CITATION.cff)

The reports are currently in French. Open the CSV registers using UTF-8 and a semicolon separator.

## Safety and scope

This is a work in progress. Requirements, risk estimates and proposed acceptance thresholds are not evidence of conformity. No physical test is marked as passed in the initial register. The platform is not certified, and the proposed software, vision pipeline and eFuses must not be relied on as validated protective functions. Do not energize an unreviewed assembly or run uncontrolled motion.

Keep the repository private until release rights, upstream licences, attribution, sponsor disclosures and confidential material have been reviewed. No open-source licence has been granted by this archive. See [RIGHTS_AND_RELEASE.md](RIGHTS_AND_RELEASE.md).


## Hardware License

Copyright © 2026 Benjamin Piras.

Original hardware designs explicitly designated as covered source are licensed under the CERN Open Hardware Licence Version 2 – Strongly Reciprocal (CERN-OHL-S-2.0).

SPDX-License-Identifier: CERN-OHL-S-2.0

Source location: https://github.com/shynoba/SO100-Robotics-Platform

Third-party components retain their respective licenses.

<!-- SO100-IMPORT-2026-12-17 -->
## Imported development sources

- [PCB design and manufacturing](hardware/PCB_IMPORT.md) — V2.30 R11d prototype; supplied checks require reconciliation with the delivered file.
- [PiVision8 and Vision Lab](vision/IMPORT_STATUS.md) — Mac training kit, NCNN export and local Pi runtime prerequisites.
- [Mechanical print files](mechanical/STL_IMPORT.md) — supplied STL meshes; editable CAD not yet supplied.
- [Vision technical notes (PDF)](docs/vision/Vision_Robotique.pdf).
- [Import status and limitations](docs/IMPORT_2026-12-17.md).

These are development snapshots, not a validated hardware/software release. Review licences and test evidence before distribution.
<!-- /SO100-IMPORT-2026-12-17 -->
