# Vision Lab pour Mac · SO-100

Entraîne un détecteur sur tes propres objets et livre ses trois profils au pilote du Raspberry Pi. Tu peux faire tout le parcours sur ton Mac, sans robot et sans compte GitHub.

## Premier essai

1. Installe [Python 3.13 pour macOS](https://www.python.org/downloads/macos/) et décompresse le ZIP dans un dossier où tu souhaites conserver tes données. La configuration testée est un Mac Apple Silicon. Les versions fixées peuvent manquer sur Mac Intel.
2. Ouvre Terminal dans ce dossier. Lance une fois `zsh Install-YOLO.command`, puis `zsh Start.command`. Le premier script installe les dépendances dans `.venv`. Le second ouvre [Vision Lab](http://127.0.0.1:8765). Garde le Terminal ouvert. Pour les sessions suivantes, seul le second script est nécessaire. Arrête le serveur avec Ctrl+C.
3. Dans **Images**, crée une classe, par exemple « cube ». Photographie trois scènes distinctes ou importe-les séparément. Ajoute aussi des vues sans objet. Dans **Annoter**, encadre chaque objet de la classe et valide chaque image.
4. Dans **Entraîner**, répartis les sessions entre entraînement, validation et test. Choisis **YOLO26 nano**, 320 px, lot de 2 et appareil automatique (MPS si disponible, sinon CPU). Le premier lancement peut télécharger les poids initiaux. Une époque suffit pour vérifier le parcours. Pour juger la qualité, compare plusieurs essais sur des scènes inédites.
5. Dans **Tester & exporter**, teste une photo du lot réservé. Choisis **PiVision 8 → Exporter** et télécharge le ZIP après la conversion. Il contient trois graphes NCNN (256 × 192, 288 × 224 et 320 × 256), leurs poids, les noms de classes, la version du jeu et les empreintes des fichiers. Les dimensions sont indiquées en largeur × hauteur.

**À partager en privé** — uniquement le fichier `pivision8-….zip` avec les résultats et les cas d’échec observés. Conserve le dossier `data/` et le modèle `best.pt` sur ton Mac. Évite de partager une sauvegarde de projet, elle peut contenir tes photos et un jeton. L’export **NCNN standard** et le bouton d’envoi au compagnon sont un parcours séparé.

[Guide de réception sur le Pi](https://github.com/shynoba/SO100-Robotics-Platform/tree/main/vision) · [Dépendances testées](requirements-tested.txt) · [Licence du moteur Ultralytics](https://www.ultralytics.com/license)

Le bouton de thème en haut à droite permet de passer du mode clair au mode sombre. Ton choix reste mémorisé dans ce navigateur ; au premier démarrage, l'application suit le thème de ton système. Changer de thème conserve le travail en cours.

## Le parcours

| Étape | Ce que tu fais | Ce qui est conservé |
| --- | --- | --- |
| Images | Définir les objets, importer ou capturer plusieurs scènes | Images originales, dimensions, session d'acquisition |
| Annoter | Encadrer tous les objets visibles et valider chaque image | Rectangles, classes, statut relu |
| Entraîner : jeu d'images | Séparer les sessions et contrôler les annotations | Répartition entraînement / validation / test |
| Entraîner : modèle | Choisir un modèle léger et lancer YOLO sur le Mac | Version figée des données, journal, mesures, poids |
| Tester & exporter | Essayer le modèle sur des images nouvelles | Vraies boîtes, score de confiance, temps de calcul |
| Raspberry | Exporter en NCNN et envoyer l'archive | Confirmation de réception et version stockée sur le Pi |

### Collecter des images utiles

Varie les distances, orientations, éclairages, arrière-plans et positions sur la table. Capture aussi des scènes avec plusieurs objets et des scènes vides. Une scène vide peut être validée sans rectangle : elle aide à apprendre que l'objet est absent.

Une rafale de photos presque identiques forme **une même session**. Change de session quand tu changes de scène ou de conditions. Les photos d'une session doivent rester dans le même lot : sinon un modèle peut sembler bon en retrouvant en validation une image très proche de son entraînement.

Le nombre d'images par classe sert de repère, pas de promesse de qualité. Un jeu plus petit mais varié et bien annoté constitue un meilleur premier essai qu'une longue rafale répétitive.

### Annoter et vérifier

Choisis la classe, dessine une boîte serrée autour de chaque objet, corrige les limites, puis valide l'image. Les images encore à relire ne partent pas à l'entraînement. En cas de plusieurs objets, ajoute plusieurs boîtes, même si les classes sont différentes.

La répartition automatique utilise les sessions entières et demande au moins trois sessions relues. Le contrôle vérifie notamment la présence de données d'entraînement et de validation, une boîte d'entraînement pour chaque classe, et l'absence de session partagée entre plusieurs lots. Tu peux aussi affecter les lots manuellement en respectant cette règle. Le lot test est recommandé pour une évaluation ultérieure.

Le téléchargement du jeu d'images crée une véritable archive YOLO avec `images/`, `labels/`, `data.yaml` et un manifeste. Les identifiants de classes sont convertis au format attendu par YOLO ; les classes du modèle restent celles de la version entraînée.

### Entraîner, puis tester

Pour le premier essai, garde le modèle **nano**, 30 époques, 640 pixels et un lot de 4. Le Mac utilise son accélération MPS si elle est disponible et sélectionnée ; sinon le CPU fonctionne aussi. Ces valeurs sont un point de départ, pas des paramètres optimaux universels.

La perte indique comment évolue l'apprentissage. Le mAP est calculé sur les données de validation. Une mesure élevée sur quelques images ne suffit pas à valider le robot : teste surtout sur de nouvelles scènes, repère les objets manqués et les détections erronées, puis ajoute des exemples de ces cas.

Chaque entraînement utilise sa propre copie du jeu d'images. Tu peux préparer de nouvelles annotations sans modifier les données d'une exécution en cours. Le bouton d'arrêt interrompt réellement le processus ; une exécution arrêtée n'est pas présentée comme réussie.

## Connecter le Raspberry Pi

Le compagnon Pi donne accès à une image caméra et reçoit des modèles. Le Mac communique avec lui sur le réseau local. **L'envoi d'un modèle le stocke ; il ne lance aucune commande du bras et ne modifie pas Foxglove.**

### 1. Copier le compagnon et préparer la caméra

Copie le dossier `pi/` sur le Raspberry, par exemple dans `~/vision-lab-pi/`. Le compagnon lui-même utilise seulement Python. Pour une caméra USB, installe OpenCV depuis les paquets Raspberry Pi OS :

```bash
sudo apt update
sudo apt install -y python3-opencv
```

Pour un module caméra branché sur le connecteur du Pi, utilise Picamera2 :

```bash
sudo apt update
sudo apt install -y python3-picamera2
```

Picamera2 dépend de la pile caméra système. Son installation via `apt`, et l'accès aux paquets système si tu utilises un environnement virtuel, suivent les recommandations du [manuel officiel Picamera2](https://datasheets.raspberrypi.com/camera/picamera2-manual.pdf).

### 2. Choisir un jeton et démarrer

Sur le Raspberry, cette commande crée un jeton pour la session Terminal :

```bash
export VISION_LAB_PI_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
printf '%s\n' "$VISION_LAB_PI_TOKEN"
```

Copie le jeton affiché dans le champ de connexion de Vision Lab. Garde cette fenêtre ouverte : si tu crées un nouveau jeton à un prochain démarrage, mets également le nouveau dans l'application.

Pour une **caméra USB** :

```bash
cd ~/vision-lab-pi
python3 companion.py --camera opencv --camera-index 0
```

Pour un **module caméra Pi** :

```bash
cd ~/vision-lab-pi
python3 companion.py --camera picamera2
```

Si ton script robot ou Foxglove utilise déjà la caméra, laisse ce script produire un JPEG partagé, remplacé de façon atomique. Le compagnon peut lire ce fichier sans ouvrir la caméra une deuxième fois :

```bash
python3 companion.py --camera file --frame-file /tmp/robot-latest.jpg
```

Ce mode demande que ton script existant actualise réellement ce fichier ; le compagnon ne crée pas ce flux à sa place.

### 3. Relier le Mac

Dans Vision Lab, saisis `http://raspberrypi.local:8766` et le jeton. Remplace `raspberrypi.local` par le nom ou l'adresse IP de ton Pi si besoin. Le test de connexion confirme l'accès au compagnon ; une capture caméra confirme ensuite qu'une vraie image est disponible.

Les deux machines doivent être sur le même réseau. Cette passerelle HTTP est prévue pour ton réseau local ; les images et le jeton circulent sans chiffrement. Elle ne nécessite pas d'ouvrir un port sur ta box Internet.

## Exporter et exécuter le modèle sur le Pi

Après un entraînement réussi, exporte en **NCNN**, puis envoie cet export au Raspberry. L'interface annonce la réception uniquement après confirmation du Pi. Le compagnon vérifie l'archive, l'extrait dans un nouveau dossier et remplace le pointeur `current.json` après installation complète. Une archive refusée conserve le modèle précédent. Les anciennes versions restent dans `~/vision-lab-models/`.

NCNN est le format recommandé ici pour le CPU ARM du Raspberry, conformément au [guide Raspberry Pi d'Ultralytics](https://docs.ultralytics.com/guides/raspberry-pi). ONNX reste disponible pour d'autres outils. Aucune vitesse en images par seconde n'est garantie avant mesure sur ton Pi.

Pour tester l'inférence réelle sur un **Raspberry Pi OS 64 bits**, prépare un environnement séparé. `--system-site-packages` permet l'accès à OpenCV et Picamera2 installés via `apt` :

```bash
sudo apt install -y python3-venv
python3 -m venv --system-site-packages ~/vision-lab-yolo
~/vision-lab-yolo/bin/python -m pip install --upgrade pip
~/vision-lab-yolo/bin/python -m pip install 'ultralytics>=8.4.14,<9' 'ncnn==1.0.20260526'
```

Puis, dans `~/vision-lab-pi/`, utilise une image locale :

```bash
~/vision-lab-yolo/bin/python infer.py --source /chemin/vers/photo.jpg
```

Ou teste dix images de la caméra partagée du compagnon. Ce Terminal doit aussi posséder le même `VISION_LAB_PI_TOKEN` que celui qui sert le compagnon :

```bash
~/vision-lab-yolo/bin/python infer.py --source companion --frames 10
```

`infer.py` lit le dernier modèle reçu et écrit une ligne JSON par image : classes, boîtes normalisées, confiance et temps mesuré. Il n'envoie aucune commande aux moteurs. Tu peux utiliser `--model DOSSIER` pour un autre export, `--conf 0.5` pour changer le seuil et `--source 0` pour une caméra USB ouverte directement. Dans ce dernier cas, cette caméra doit être libre.

La conversion NCNN et l'inférence reposent sur Ultralytics et NCNN ; leur installation peut dépendre de la version Python et de l'architecture du Pi. Les explications de chargement des dossiers exportés sont dans la [documentation NCNN d'Ultralytics](https://docs.ultralytics.com/integrations/ncnn/).

## Sauvegardes et confidentialité locale

Le dossier `data/` contient ton travail persistant. Utilise le bouton de sauvegarde pour télécharger l'archive du projet avant une restauration ou un déplacement. La restauration remplace le projet courant après confirmation.

Le jeton Pi est stocké sur ton Mac dans les données locales du projet et n'est pas renvoyé aux vues de l'interface. La sauvegarde conserve les réglages et ce jeton : garde-la privée et renouvelle le jeton si tu partages ton projet. L'installation des dépendances et le téléchargement des poids initiaux nécessitent Internet ; l'annotation d'images locales fonctionne hors ligne.

## Si quelque chose bloque

| Problème | À vérifier |
| --- | --- |
| `Start.command` ne s'ouvre pas | Lance-le depuis Terminal avec `zsh /chemin/vers/Start.command`. Installe Python 3.10+ si le message le demande. |
| La page ne répond plus | La fenêtre du serveur doit rester ouverte. Recharge la page après avoir relancé `Start.command`. |
| Le port 8765 est déjà utilisé | Ferme l'autre instance de Vision Lab. Pour un port différent : `.venv/bin/python server.py --port 8767`, puis ouvre `http://127.0.0.1:8767`. |
| Caméra du Mac refusée | Autorise le navigateur dans Réglages système → Confidentialité et sécurité → Caméra. Utilise l'adresse locale HTTP de l'application. |
| Pi inaccessible | Vérifie le nom/IP, le réseau commun et la fenêtre du compagnon ouverte. Le compagnon écoute sur le port 8766. |
| Erreur de jeton | Recopie le jeton actuel du compagnon ; un redémarrage avec un nouveau jeton demande la mise à jour du Mac. |
| Pi connecté mais pas d'image | Vérifie le type de caméra, ses dépendances et si ton autre script l'utilise déjà. Utilise `--camera file` pour partager son image existante. |
| YOLO indisponible | Exécute `Install-YOLO.command`, puis arrête et relance le serveur pour utiliser le même environnement. |
| Mémoire insuffisante / échec MPS | Réduis le lot d'images à 1 ou 2, choisis le modèle nano, ou essaie le CPU. |
| Export en échec | Lis le journal. Relance `Install-YOLO.command` pour installer les convertisseurs explicites si un paquet manque. L'archive n'est proposée qu'après succès réel. |
| Le modèle détecte mal | Vérifie d'abord les rectangles et les scènes nouvelles : éclairage, distance, arrière-plan, objets partiellement visibles. Ajoute des exemples de ses erreurs, puis réentraîne. |

## Ce qui inspire cette reconstruction

Le parcours réduit les réglages à l'essentiel et reprend des pratiques établies : rectangles modifiables et relecture comme dans [CVAT](https://docs.cvat.ai/docs/manual/basics/shape-mode-basics/), jeux d'entraînement / validation / test distincts comme expliqué par [Roboflow](https://roboflow.com/blog/train-test-split), et entraînement / export avec le [moteur officiel Ultralytics](https://docs.ultralytics.com/quickstart/). Le découpage par sessions évite de distribuer des vues proches de la même acquisition entre les lots.

## Vérifier l'application et le compagnon

Depuis le dossier de l'application :

```bash
python3 -m unittest discover -s pi -p 'test_*.py' -v
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

Ces tests vérifient la persistance du projet, les données YOLO, l'authentification, les échanges HTTP Mac → compagnon Pi, le transfert, les limites d'archives, le refus des chemins dangereux et la conservation de la version précédente en cas d'échec. Le test de capture contrôle les dimensions et les octets d'un véritable JPEG. Les tests de transport emploient des poids factices : ils ne remplacent pas un véritable entraînement ou un essai de caméra sur le Raspberry.

Les résultats vérifiés et leurs limites sont détaillés dans [VALIDATION.md](VALIDATION.md). Les versions directes installées et testées sur ce Mac figurent dans `requirements-tested.txt`.

L’installateur Mac utilise les versions fixées dans `requirements-tested.txt`, qui ont passé la vérification d’entraînement et d’export sur ce Mac. `requirements.txt` décrit les plages de compatibilité pour le développement.
