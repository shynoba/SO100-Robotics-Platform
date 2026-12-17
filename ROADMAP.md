# Development roadmap

Status vocabulary: `Draft` = artifact exists, not reviewed; `In progress` = implementation started; `Blocked` = dependency missing; `Ready for review` = evidence available; `Validated` = acceptance criteria met and evidence recorded. No percentages are assigned without a measurable baseline.

## M0 — Documentation baseline (current)

| Item | Status | Evidence / next action |
|---|---|---|
| SYS-001 Functional specification | Draft | [Report](docs/SO100_Cahier_des_charges.pdf); approve objectives |
| SYS-002 Architecture | Draft | [Diagram](architecture/SYS-002.svg); reconcile with actual hardware |
| SYS-003 Interfaces | Draft | [Interfaces](architecture/SYS-003_Interfaces.md); confirm pinout |
| SYS-004 Traceability | Draft | [Register](validation/SYS-004_Tracabilite.csv); approve requirements |
| SAF-001/002/003 Safety documentation | Draft | [FMEA](validation/SAF-002_AMDEC.csv); review assumptions and high-priority actions |
| VAL-001 Verification | Draft | [Plan](validation/VAL-001_Plan.md); freeze criteria |
| Repository tooling | Ready for review | `python3 scripts/check_repository.py` and unit tests |

**Exit criterion:** actual hardware revision identified, proposed requirements reviewed, open safety decisions recorded.

## M1 — Design configuration and digital model

- [ ] Import the exact KiCad release selected for fabrication, BOM, CPL and fabrication files; record revision and source.
- [ ] Record the actual SO-100 mechanical variant and CAD source/licence.
- [ ] Derive real joint axes, offsets, geometry, limits and calibration convention.
- [ ] Implement forward kinematics, inverse kinematics and Jacobian; compare against CAD.
- [ ] Build an actual URDF/Xacro and verify frames and joint limits in simulation.
- [ ] Import the stable vision pipeline, its dependencies, model provenance and original benchmark logs.

**Exit criterion:** configuration is reproducible and mathematical model is checked against geometry; no fabricated dimensions.

## M2 — Bench electronics and safety

- [ ] Complete schematic, PCB and protection review (G0).
- [ ] Record a safe test setup and perform T01 inspection (G1).
- [ ] Complete T02–T06 under controlled bench conditions (G2).
- [ ] Implement and test startup, communications and independent shutdown provisions T07–T09 (G3).
- [ ] Close critical discrepancies or explicitly block further tests.

**Dependency:** actual PCB, approved thresholds, suitable instruments and competent review.

## M3 — Motion and software integration

- [ ] Import actual firmware and ROS 2 packages, with dependency versions.
- [ ] Verify motor identification, calibration and limits.
- [ ] Perform confined mechanical checks T10/T11/T13 (G4), after previous gates.
- [ ] Measure state publication, perception and UI behavior V14–V16/T12 (G5).
- [ ] Compare simulation to measured behavior.

## M4 — Autonomous manipulation

- [ ] Calibrate camera and robot coordinate transforms.
- [ ] Define a repeatable, confined pick-and-place experiment.
- [ ] Record accuracy, success rate, latency and failure cases (V17).
- [ ] Only after validation, expand to second arm and investigate imitation learning.

## M5 — Reproducibility and scientific dissemination

- [ ] Independent installation test (V18).
- [ ] Verify licences, permissions, source attribution and sponsor disclosure.
- [ ] Publish a documented release, dataset or report with measured results and limitations.
- [ ] Optionally archive a reviewed release on Zenodo and associate the DOI with ORCID.

## Current blockers

The exact hardware production revision has not been verified in this repository. Hardware files and actual ROS 2/vision/firmware sources are absent; physical experiments have not been performed here. The original ISIR report is deliberately excluded. No public release is authorized by this package.
