# Vision du SO-100

[**Télécharger Vision Lab pour Mac**](https://raw.githubusercontent.com/shynoba/SO100-Robotics-Platform/main/vision/SO100-Vision-Lab-Mac.zip) · [Guide Mac](vision_lab/README.md) · [Mesures PiVision](benchmarks/README.md)

## 1. Sur le Mac de la personne qui entraîne le modèle

Le ZIP contient le code et les lanceurs. Aucun accès au Raspberry Pi, au dépôt en écriture ou au robot n’est nécessaire. Utiliser Python 3.13 sur Mac Apple Silicon. Après décompression, ouvrir un Terminal dans le dossier `SO100-Vision-Lab`.

```bash
zsh Install-YOLO.command
zsh Start.command
```

Dans [Vision Lab](http://127.0.0.1:8765), choisir un objet simple, annoter plusieurs scènes et réserver une session entière au test. Entraîner **YOLO26 nano** à 320 px, puis tester une photo inédite. Dans **Tester & exporter → PiVision 8**, cliquer sur **Exporter**, attendre la fin des trois conversions et télécharger `pivision8-….zip`.

Transmettre ce ZIP en privé avec les classes, les conditions de prise de vue, les résultats sur scènes inédites et quelques erreurs typiques. Garder la sauvegarde complète sur le Mac. Elle peut contenir des photos et un jeton de connexion. Conserver aussi `best.pt` si un futur entraînement ou un autre export est envisagé.

## 2. Sur le Mac qui pilote le Raspberry Pi

Depuis la racine du dépôt à jour, avec les [prérequis locaux de PiVision](pivision/README.md), remplacer la cible SSH et le chemin par ceux de la session.

```bash
cd vision/pivision/PiVision8
bash Live.command utilisateur@robot.local "$HOME/Downloads/pivision8-exemple.zip"
```

Vérifier la mention **Prêt · ZIP PiVision 8** dans [l’interface](http://127.0.0.1:18778). Commencer avec **256 × 192**, **4T-direct** et **Performance**. Tester aussi les deux profils plus grands sur les mêmes objets. Vérifier les classes et les boîtes, notamment sur les petits objets. Exporter le CSV et suivre [VIS-001](VIS-001_Benchmark.md).

La session utilise le moteur NCNN, les allocateurs, les réglages CPU, la file bornée et le filtre d’âge de la V8. Chaque graphe a été exporté directement depuis les poids entraînés. Le ZIP n’est pas appliqué au modèle de référence. Pour y revenir, arrêter le lanceur avec Ctrl+C et relancer sans le second argument. Le transfert ne commande aucun moteur.

## 3. Pour contribuer au code

Les sources de l’application sont dans [vision_lab](vision_lab/). Depuis la racine, régénérer le ZIP après modification avec `python3 vision/build_mac.py`. La CI vérifie son contenu avec `--check`. Les données, poids et réglages locaux restent hors du dépôt. Le [statut technique](IMPORT_STATUS.md) précise les essais effectués et les dépendances privées.
