# Vision import status

| Component | State | Next action |
|---|---|---|
| PiVision8 | Active candidate, original archive retained | V5 files supplied locally; test on Mac/Pi |
| PiVision5 | Full supplied source snapshot, installed locally and ignored by Git | Review rights; verify original model and runtime |
| PiVision7 | Historical local snapshot | Keep as rollback reference |
| Vision Lab | Source imported | Reinstall environment; run hardware tests; review dependency licences |
| YOLO/NCNN weights | Not supplied | Retrieve exact model and hash, verify redistribution rights |
| Benchmark data | Not supplied as raw CSV | Export reproducible runs; separate display FPS from detector throughput |
| [Vision notes (French)](../docs/vision/Vision_Robotique.pdf) | Supplied report, earlier experiments | Preserve as background, not V8 validation |

No dependency installation or model training has been performed by the import.
