# Vision import status

| Component | State | Next action |
|---|---|---|
| PiVision8 | Active candidate, original archive retained | V5 files supplied locally; test on Mac/Pi |
| PiVision5 | Full supplied source snapshot, installed locally and ignored by Git | Review rights; verify original model and runtime |
| PiVision7 | Historical local snapshot | Keep as rollback reference |
| Vision Lab | [Mac kit](README.md) and three-profile NCNN export | Test on a second Mac and the physical Pi |
| YOLO/NCNN weights | Not supplied | Retrieve exact model and hash, verify redistribution rights |
| Benchmark data | [Historical timing data](benchmarks/README.md) | Repeat under controlled settings with new weights |
| [Vision notes (French)](../docs/vision/Vision_Robotique.pdf) | Supplied report, earlier experiments | Preserve as background, not V8 validation |

The public Mac kit excludes local data, weights, V5 sources and Docker images. See the [Mac validation notes](vision_lab/VALIDATION.md).
