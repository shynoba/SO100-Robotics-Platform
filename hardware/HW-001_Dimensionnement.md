# BP-SO100-HW-001 — Note de dimensionnement

Révision 0.1 — 17 décembre 2026 — Projet personnel, document de travail.

Hypothèses de travail reprises de SAF-001 : 12 V, 16 A annoncés, dix servos et courant de blocage unitaire de 2,7 A à confirmer sur la fiche du modèle effectivement acheté.

- Budget nominal annoncé : 12 × 16 = 192 W.
- Blocage théorique : 5 × 2,7 = 13,5 A par bras ; 27 A et 324 W pour deux bras. Ce n'est pas le courant d'utilisation normal.
- Pertes dans une liaison : P = I²R ; chute : ΔV = IR. Pour un shunt, Vsh = IRsh ; vérifier puissance et plage de mesure.
- Énergie de condensateur : E = CV²/2. Les transitoires et éventuels retours d'énergie nécessitent des mesures.

Revue préalable : eFuse et fusible, limites de température et courant, vias et cuivre, borniers, shunts, masse et USB, sélectivité des deux voies, source et refroidissement. Ne pas déduire une capacité admissible du seul nombre de couches. Les valeurs de composants, seuils et calculs de résistance restent à renseigner après examen du schéma définitif.
