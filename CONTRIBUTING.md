# Development workflow

1. Open a task describing the requirement, affected configuration, deliverable and acceptance criteria.
2. Work on one coherent change. Use short commit messages such as `docs: revise SYS-003 pinout`, `feat: add calibrated joint model`, `test: add reproducible latency benchmark`.
3. Run the relevant local checks; record physical tests only when actually performed with an approved procedure.
4. Update the roadmap, linked requirements, test records and changelog where appropriate.
5. Review the diff for passwords, tokens, private data, proprietary designs and licence obligations before pushing.

## Experimental evidence

A test marked as passed must include the hardware/software revision, date, operator, equipment, criterion, measured result, uncertainty or stated measurement limits, and evidence path. A draft report, a simulation, a script passing unit tests or an estimated FMEA score is not a physical validation.

Never modify previously published measurement data silently: preserve originals and document corrections separately. Use the template under `experiments/`. Do not include unsafe test instructions without reviewed procedures and suitable supervision.
