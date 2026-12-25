# PiVision sur Raspberry Pi 4

Les essais des 15 et 16 décembre 2026 comparent des versions du logiciel de vision autour de YOLO26n et NCNN. La scène, le JPEG, le réseau et la résolution du détecteur varient. Ces relevés historiques ne permettent pas d’isoler le gain de chaque modification.

![Débit et délai médian des cinq configurations](performance.svg)

| Essai | Images | Durée (s) | Résultats/s | Affichés/s | Détecteur p50 (ms) | Total p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| RoboVision JSON | 100 | 28,25 | ≈ 3,54 | — | 99,38 | 165,35 | 1 129,30 | 1 141,00 | 1 166,50 |
| PiVision 6 · 320 | 1 442 | 155,41 | 9,27 | — | 79,41 | 104,90 | 126,70 | 152,30 | 475,80 |
| PiVision 6 · 256 | 876 | 62,21 | 14,06 | — | 48,19 | **68,00** | 86,60 | 131,70 | 410,60 |
| PiVision 7 · 256 | 2 441 | 133,89 | **18,22** | **18,21** | 50,76 | 90,70 | 120,90 | 158,50 | 553,90 |
| PiVision 8 · 256 | 1 363 | 81,70 | 16,67 | 14,87 | 51,69 | 98,40 | 140,10 | 232,60 | 566,50 |

**La V7 fournit le plus de résultats par seconde.** La V6 à 256 px donne le délai médian le plus court. Quand deux requêtes se chevauchent, la suivante peut déjà être en cours à l’arrivée du résultat précédent. Ainsi, les 18,22 FPS de la V7 correspondent à environ 55 ms entre deux réponses et à 90,70 ms de délai médian par image.

**La V8 distingue les résultats reçus de ceux affichés.** Sur la séquence retenue, 147 résultats sur 1 363 n’ont pas été dessinés. Le seuil d’âge était de 150 ms. La cible de 20 FPS reste à vérifier sous charge ROS 2. Aucun de ces essais ne mesure la précision du modèle réentraîné.

## Recalcul

Depuis la racine du dépôt, exécuter `python3 vision/benchmarks/report.py`. Le [CSV des mesures](timings.csv) reprend les champs de calcul des cinq exports, dans l’ordre d’origine, avec les durées arrondies à 0,0001 ms. Les colonnes manquantes restent vides.

- **Initial** reprend les 100 cycles de `RoboVision-json-85.json` à trois threads. Sans horodatage de fin, le débit est estimé par 1 000 divisé par la moyenne des cycles en ms, en supposant une exécution séquentielle sans pause. Douze cycles dépassent une seconde. L’inverse du cycle médian donne 6,05 FPS et surestime ici le débit global. Le cycle initial et le champ `total` des autres versions ont des périmètres différents.
- **V6a, V6b, V7 et V8** correspondent aux exports UTC du 15 décembre à 23 h 22 min 11 s, 23 h 25 min 35 s, 23 h 37 min 05 s et 23 h 45 min 11 s. Pour chaque export, on garde la plus longue séquence consécutive à réglages constants en nombre d’images, sans supprimer les valeurs extrêmes. Toutes utilisent `4T-direct`, un seul moteur.
- Les largeurs réseau sont 320 puis 256 px en V6 (hauteurs absentes des journaux), 256 × 192 en V7 et V8. Les JPEG sont respectivement 640 × 360 à 80 %, 320 × 180 à 65 %, 320 × 180 à 45 % et 256 × 144 à 65 %. V7 et V8 utilisent le mode Performance (`overlap`).
- **Débit** = (N − 1) / intervalle en secondes entre la première et la dernière fin. Pour l’affichage on compte uniquement les `drawn=true` après la première fin. Une image sans objet compte aussi. **Détecteur** = `ms`. **Total** = `total` côté client, de la préparation à la fin du traitement de la réponse, rendu éventuel compris. L’exposition du capteur et le mouvement du bras ne sont pas chronométrés.
- p50 désigne la médiane. p95 et p99 utilisent les rangs supérieurs de la série triée. Pour comparer deux nouveaux modèles, appliquer le [protocole VIS-001](../VIS-001_Benchmark.md) sur les mêmes images et conserver les résultats de précision par classe.

## Reproduire le tableau du dépôt

Le [tableau I en SVG](table.svg) utilise les mêmes séquences et statistiques que ce rapport. Depuis la racine du dépôt, lancer `python3 vision/benchmarks/build_table.py` avec LaTeX, les paquets `standalone`, `array` et `booktabs`, ainsi que `dvisvgm`. Le script remplit le [gabarit LaTeX](table.tex) et convertit les caractères en tracés vectoriels.
