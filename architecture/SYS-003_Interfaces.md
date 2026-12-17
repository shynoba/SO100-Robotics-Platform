# BP-SO100-SYS-003 — Interfaces

Révision 0.1 — 17 décembre 2026 — Projet personnel, document de travail.

Les interfaces ci-dessous sont une spécification cible, pas un brochage de fabrication. Confirmer le schéma et la révision PCB avant tout raccordement.

| ID | Interface | Données / énergie | À figer |
|---|---|---|---|
| I01 | Source → PCB | 12 V DC, 16 A annoncés | polarité, fusible, câble, connecteur, courant et transitoires |
| I02/I03 | PCB → bras A/B | 12 V, retour GND | pinout, section, courant par branche, chemins de retour |
| I04/I05 | Pi → servos A/B | UART TTL via interface adaptée | niveaux logiques, débit, ID, demi-duplex, masse, timeout |
| I06 | INA226 → MCU | I²C | adresses, shunt, cadence, précision, réaction à perte |
| I07 | MCU ↔ Pi | télémétrie / défauts | transport, format, horodatage, version, délai |
| I08 | Caméra → Pi | images | résolution, format, cadence, calibration, horodatage |
| I09 | Arrêt indépendant → coupure | inhibition matérielle proposée | architecture, état au défaut, réarmement, validation |
| I10 | Pi ↔ opérateur | commandes / états | authentification, limites, perte de connexion |

Le connecteur USB et les injections 12 V sont à examiner pour tout chemin qui contournerait les protections. Les valeurs de sécurité ne sont pas fixées par ce document.
