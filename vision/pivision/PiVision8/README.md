# PiVision 8 · essai d’un modèle entraîné sur Mac

Depuis ce dossier, lancer `bash Live.command utilisateur@robot.local /chemin/pivision8-modele.zip` avec un ZIP issu du bouton **PiVision 8**. Le modèle est chargé pour cette session seulement. Le lanceur copie le ZIP dans un dossier privé sur le Pi et tente de le retirer en quittant. Après une coupure réseau, vérifier le dossier temporaire si nécessaire. Utiliser uniquement des modèles de provenance connue. Les empreintes détectent les erreurs de transfert, sans authentifier l’auteur.

Le lecteur vérifie les fichiers, les classes et les trois dimensions. Le moteur charge les graphes préexportés depuis un dossier temporaire. Sans ZIP, les conversions V5 et leurs contrôles d’empreintes restent inchangés. [Parcours complet](../../README.md) · [Prérequis locaux](../README.md)

# PiVision8 — réactivité et mesures

Le dossier PiVision8 est la version de travail importée. Le pack v2 installe PiVision5 à côté (ignoré par Git jusqu’à revue des droits), ou définir PIVISION5_DIR vers une autre copie locale. Fermer les lanceurs de benchmark précédents. `bash PiVision8/Live.command utilisateur@robot.local`. Saisir le mot de passe sudo du Pi si demandé. Interface : http://127.0.0.1:18778. Le port du conteneur est 8778, publié en loopback seulement. Le moteur utilise l’image Docker existante et le détecteur V5. Le volume des modèles est en lecture seule. La caméra est celle du Mac, aucun accès aux moteurs.

## Modes
- Équilibré : cible de cadence (maximum logiciel), un seul calcul à la fois, au maximum deux requêtes en vol. Régulation de l'espacement des captures selon le temps de service, la file côté Pi et la fréquence de résultats périmés. La cadence réelle dépend aussi de la caméra et du réseau. Le plafond de 20 FPS peut être réduit à 18 ou 15.
- Performance : ordonnanceur V7, pour comparaison directe. Latence : une seule requête en vol.
- Filtre d'âge : un résultat caméra trop vieux n'est pas dessiné. Les mesures d'inférence restent dans le CSV; compter séparément détections et résultats affichés. L'âge logiciel est compté depuis le callback vidéo (ou, si absent, depuis la préparation pour le filtre), pas depuis l'exposition. Ce filtre n'est pas une fonction de sécurité robotique. Le canvas est vidé lors de l'arrêt ou après une interruption prolongée.

## Diagnostic transport
Le ping HTTP périodique est un aller-retour applicatif (pas ICMP). `body_read` mesure la lecture du corps par Python, pas toute la transmission. `ttfb` est le délai de fetch jusqu'aux headers; `response_parse` inclut la réception restante et le parsing JSON. `server` couvre admission à fin calcul, `handler` couvre traitement HTTP côté Pi avant sérialisation de la réponse, `post_worker` mesure le délai entre fin travail et réponse. `transport` reste le résidu HTTP (RTT moins durée serveur), pas une mesure réseau pure. TCP_QUICKACK est une indication par socket, appliquée si Linux la supporte; aucun réglage système modifié. Les horloges Mac/Pi ne sont pas synchronisées pour ces mesures de durées.

## Comparaison
Même scène, même profil, même JPEG, 60 s après échauffement, réinitialisation puis export par mode. Commencer 256 × 192, 4T-direct, 320 px JPEG 65 %, mode Équilibré, cible 20, âge 150 ms. Tester Performance et Latence, puis 18 FPS en Équilibré. Comparer FPS affichés, p50/p95/p99, âge, file et résultats masqués. Tester les profils 3T-direct/3T-direct0 pour la cohabitation ROS. Pas de quantification INT8, pas de changement des poids, pas de WebSocket dans cette version. L'autotuning sur une image ne valide pas la précision sur le dataset.

## Limites
Les tests matériels restent à réaliser. Le réglage adaptatif et QUICKACK sont expérimentaux, les gains de latence ne sont pas garantis. Le lanceur dépend de PiVision5 présent localement. Les mesures p95/p99 du tableau sont glissantes (120 observations); le CSV permet une analyse de session complète.


## Import dans SO100-Robotics-Platform
Le lanceur a été adapté pour demander une cible SSH explicite ; les sources originales non modifiées sont archivées hors Git. Les fichiers V5 sont inclus dans le pack local v2, mais pas destinés au dépôt public en l’état. Les modèles ne sont pas inclus. V8 n’est pas déclarée stable sur la seule base de ce ZIP.
