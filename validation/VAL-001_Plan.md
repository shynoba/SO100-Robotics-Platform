# BP-SO100-VAL-001 — Plan de vérification

Révision 0.1 — 17 décembre 2026 — Projet personnel, document de travail.

## Séquence de réception
1. G0 : figer nomenclature, schéma, versions logicielles et limites ; revue de risques.
2. G1 : inspection hors tension T01 ; vérification par personne compétente.
3. G2 : essais électriques T02–T06 sur charge adaptée et banc protégé, sans servos.
4. G3 : T07–T09 sans mouvement libre ; validation de coupure et redémarrage.
5. G4 : T10/T11/T13 avec retenue et confinement ; limites approuvées avant essais motorisés.
6. G5 : V14–V16 et T12 hors mouvement puis intégration progressive.
7. G6 : V17/V18 ; extension deuxième bras uniquement après validation du budget électrique et des défauts communs.

Ne jamais improviser de court-circuit ou bloquer volontairement un servo sous puissance. Pas de personnes dans l'enveloppe de mouvement. Un échec entraîne l'arrêt des essais concernés, l'ouverture d'un écart et une nouvelle revue.

## Enregistrement
Pour chaque ligne du registre VAL-001 : configuration, instruments, limites préalables, données brutes, résultat, incertitude, décision, date et preuve. Aucun résultat n'est présumé. Les seuils non approuvés bloquent la réception.

Les identifiants T01–T13 sont repris de SAF-001 ; V14–V18 sont des compléments proposés. Les identifiants F du cahier des charges sont préfixés SYS-, ceux de l'AMDEC SAF- pour éviter leur collision.
