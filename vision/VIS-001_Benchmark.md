# BP-SO100-VIS-001 — Protocole vision

Révision 0.1 — 17 décembre 2026 — Projet personnel, document de travail.

Pi 4 / NCNN / YOLO26n : fixer commit, modèle, résolution, nombre de threads, version OS, température et charge CPU. Séparer temps d'inférence, latence capture-résultat et fréquence d'affichage. Utiliser un jeu d'images identifié, échauffement, répétitions et données brutes ; consigner P50/P95/P99 et maximum observé. Vérifier la qualité de détection avant et après toute optimisation. Un affichage à 20 Hz ne démontre pas une inférence à 20 Hz.

## Comparer deux entraînements

Archiver pour chaque essai le SHA-256 du ZIP, les classes, la version du jeu de données et le CSV. Utiliser les mêmes scènes réservées, réglages JPEG, profil, seuil de confiance, mode et filtre d’âge. Après échauffement, réinitialiser les compteurs et enregistrer au moins trois séquences de 60 s par modèle. Comparer les erreurs par classe, les résultats/s, les affichages/s, les délais et les résultats masqués. Rapporter séparément les sessions avec et sans charge ROS 2.

[Mesures historiques et calcul](benchmarks/README.md) · [Notes pédagogiques](../docs/vision/Vision_Robotique.pdf)
