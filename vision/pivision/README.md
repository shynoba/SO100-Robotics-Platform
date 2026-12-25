# PiVision — active development

- `PiVision8/`: working baseline supplied in December 2026. Stability on real hardware is not established by this import.
- PiVision7: original snapshot retained outside the repository in the local archive. Future versions belong in Git history, not copied folders.
- PiVision5: supplied and installed locally beside V8 (ignored by Git). Both V7 and V8 require `fast_ncnn.py`, `rectangle.py`, `essais.py`, `profils.py`, `liaison.py`, `exemple.jpg`. Alternatively set `PIVISION5_DIR`. The original V5 launcher retains machine-specific configuration and must not be published without review.
- Existing Raspberry Pi `robo-vision` Docker image and its `/data` model mount are required. No weights or Docker build recipe supplied.

On the Mac, after local import and verification of SSH host keys:

```bash
cd vision/pivision/PiVision8
# Session with a collaborator’s PiVision 8 export
bash Live.command user@robot.local "$HOME/Downloads/pivision8-example.zip"
# After Ctrl+C, restart with the original model
bash Live.command user@robot.local
```

This invokes the existing SSH/Docker workflow and does not command motors. The import itself never runs this launcher. No actual Pi, inference, or camera test was run here. `PIVISION_HOST` is an alternative to the positional SSH target.

Keep private config and model weights outside Git until their licences are reviewed. See `../IMPORT_STATUS.md`.
