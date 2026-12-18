# Vérifications de la V2 CAO

- 32 maillages et 1 191 206 triangles vérifiés contre l’assemblage source. Cinq actionneurs chargés dans MuJoCo 3.17.0 sur macOS ARM64.
- Démo de 12 secondes exécutée sans fenêtre. Les 240 lignes de télémétrie montrent le déplacement des cinq axes et du point outil. Les maillages mobiles sont restés à au moins 18,7 mm du plan du socle sur les poses échantillonnées toutes les 40 ms.
- Huit tests réussis, dont le chargement des deux modèles, le suivi des trois consignes de pince et la vérification du parallélisme des mors.
- Le test WebSocket de bout en bout a été bloqué par l’interdiction d’ouvrir un port local dans l’environnement de vérification. La fenêtre MuJoCo a également été indisponible dans cet environnement. L’aperçu animé provient des positions de la simulation MuJoCo, avec un rendu hors écran séparé.
- Les collisions entre pièces, le serrage et les efforts des servos restent à valider.

## Intégration ROS 2 et Foxglove

- Le 18 décembre 2026, le bridge ROS 2 Lyrical a tourné sur le Raspberry Pi et MuJoCo sur le Mac. La démo envoyée depuis Foxglove a reçu l’accusé `Trajectoire reçue : 3 point(s)`. Les cinq angles ont été reçus dans Foxglove et leurs courbes montrent la réponse du bras.
- Le layout `SO100_Foxglove_V2.json` a été importé et vérifié dans Foxglove Desktop 3.8 avec les onglets Pilotage et Pose libre. L’affichage en degrés est calculé dans Foxglove à partir de la télémétrie ROS en radians.
