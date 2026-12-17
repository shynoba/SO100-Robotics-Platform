# PCB — V2.30 dual UART, prototype R11d

Open [`kicad/SO100_V230_DUAL_UART.kicad_pro`](kicad/SO100_V230_DUAL_UART.kicad_pro) with KiCad 10 (archive reports 10.0.8). Local symbol/footprint tables and libraries are retained beside the project. KiCad 9/10 standard 3D models are referenced but not bundled.

The supplied board file identifies itself as `2.30-DUAL-UART-PROTOTYPE-R11d`; four copper layers, 90 × 70 mm according to the accompanying notes, 1.6 mm nominal thickness. This supersedes older design assumptions in the preliminary system reports; review those documents against the actual schematic before claiming consistency.

- [Schematic PDF](kicad/SCHEMA.pdf) — supplied export.
- [Manufacturing instructions](manufacturing/LIRE_AVANT_UPLOAD.md) — original French notes.
- [Gerber ZIP](manufacturing/gerbers/GERBERS_SO100_Routage_Final_4L.zip) and [assembly variants](manufacturing/assembly/).
- [Routing preview](renders/SO100_V230_DUAL_UART-F_Cu.svg) — supplied preview, not a physical photograph.
- [SPICE models and logs](simulations/) — simulations, not physical measurements.
- [Imported checks](verification/imported/) — historical evidence.

## Verification gate

Actual PCB SHA-256: `b53be5eca330375a8184b8c4a2886ade9267b51e1c9b28f6013285d72bd2efe2`

Hash stated in supplied routing audit: `d9fc69036725be83de746ff9b302cab364ce16d3dcceef8566ea74e38e95d6dc`

**Mismatch.** The supplied DRC/ERC JSON reports zero reported violations under the enabled checks, but some checks were ignored and the audit hash does not match the delivered PCB bytes. Do not treat these reports or the existing Gerbers as freshly verified for this exact revision. Re-run DRC/ERC with exclusions documented, regenerate Gerbers and assembly files from the same commit, verify placement and confirm via-under-paste treatment before manufacture. Physical current, braking and thermal testing remain pending. No new KiCad DRC/ERC was executed here.

## Licensing

The existing `hardware/LICENSE` and repository notices are not changed by the import. CERN-OHL-S-2.0 applies only to original sources explicitly designated and cleared by the rights holder. Audit the embedded symbol and footprint origins, third-party notices and any patent concerns before publishing. Do not assume the whole archive is covered by the hardware licence.
