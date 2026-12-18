# Modèle CAO et repères

## Sources et échelle

`models/cad_meshes/` contient les fichiers de travail locaux quand le pack CAO est installé. Ces maillages sont hors dépôt, car l’assemblage intègre des géométries tierces dont les droits de redistribution restent à confirmer.

Les 32 groupes de triangles proviennent de `Robot_Pince_Horizontale_BLEU.stl` (59 560 384 octets, SHA-256 `e76a8aa08b9a8371c0ae9d2b9eac6df4052ebdc79ef675b4b7ddee9293423aac`). L’assemblage homologue `Robot_Pince_Horizontale_Bleu.3mf` donne les noms et la segmentation des pièces. La comparaison des 1 191 206 triangles du STL avec le 3MF, après application des transformations, donne un écart maximal de coordonnées de 7,63 nanomètres, dû à l’arrondi du STL. Les fichiers de `models/cad_meshes/` sont exprimés en mètres et les pièces sont recentrées sur leur repère cinématique. Ils servent au rendu dans MuJoCo. Les références d’impression restent dans le dossier CAO d’origine.

Les quatre axes viennent de `body_frames.json` et les transformations du montage de pince de `wrist_interface.json` et `wrist_horizontal/manifest.json` de l’étude CAO d’octobre 2026. La pose CAO correspond à la consigne `[0, -40, 55, -15, 18]` en degrés. L’origine monde se trouve sous l’axe de base, au niveau de la face d’appui du socle. Le champ `tool_*_m` représente le centre outil rattaché au poignet pour l’ouverture nominale.

| Articulation | Distance au pivot précédent |
| --- | ---: |
| Épaule | 78,7 mm |
| Coude | 116,1 mm |
| Poignet | 134,4 mm |

Distances entre centres de pivots en 3D, y compris les déports.

## Pince

Le joint `gripper` entraîne l’engrenage droit et le coupleur. Cinq liaisons passives modélisent l’engrenage gauche, les deux bielles et les deux rotations de compensation qui gardent les mors parallèles. Les pivots reprennent les centres d’alésage de l’étude CAO et les bielles de 40 mm. Les liaisons imposent le synchronisme des roues et des parallélogrammes. Le contact des dents, le jeu et la flexion restent hors modèle.

L’angle de levier vaut `63° − gripper_deg`. À `gripper_deg = 18°`, les leviers sont à 45° comme dans le STL. Dans le modèle cinématique idéal, l’écart minimal entre les profils des mors varie de 2,9 à 37,2 mm pour les commandes de 0 à 35°. Ces valeurs viennent des contours CAO et ne fixent pas les butées des servos.

## Dynamique et limites

Les masses et inerties utilisent les maillages fermés, avec une densité équivalente de 930 kg/m³ pour les pièces imprimées et 55 g par enveloppe de servo. Le socle est fixé. Les positions évoluent sous gravité avec des actionneurs de position et des gains provisoires. Les maillages du bras et de la pince ont les contacts désactivés dans cette version. La démo peut vérifier le suivi d’une trajectoire en simulation, mais le mouvement sur toute la plage, les collisions, le serrage et les efforts réels restent à valider.

Le bridge WebSocket Foxglove de la V1 conserve le même contrat et fonctionne indépendamment du choix du modèle. La connexion est locale et réservée à la simulation. L’intégration ROS 2 et les offsets, directions et butées du matériel seront à établir séparément.

[Référence MJCF pour les géométries, maillages et égalités de joints](https://mujoco.readthedocs.io/en/latest/XMLreference.html)
