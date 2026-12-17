# BP-SO100-MTH-001 — Modèle cinématique initial

Révision 0.1 — 17 décembre 2026 — Projet personnel, document de travail.

Modèle générique de chaîne sérielle : T(q) = A₁(q₁)…Aₙ(qₙ). Pour des articulations de rotation, Jvᵢ = zᵢ₋₁ × (pₑ − pᵢ₋₁) et Jωᵢ = zᵢ₋₁. Un modèle DH ne devient spécifique au SO-100 qu'après identification de ses axes, longueurs, offsets et limites.

À faire : relever les repères CAO de la révision mécanique réelle ; distinguer axes de pose et pince ; comparer la pose calculée à la CAO puis aux mesures physiques. Ne pas inventer les dimensions. Le script fourni est un exemple planaire à deux articulations pour tester le principe, pas le modèle réel du SO-100.
