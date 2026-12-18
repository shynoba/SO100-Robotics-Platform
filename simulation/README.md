# SO-100 — MuJoCo et ROS 2

La simulation articule le bras à pince horizontale. Le modèle CAO utilise les 32 pièces du STL assemblé. Le dépôt fournit aussi un modèle simplifié utilisable dès l’installation. La rotation de base, l’épaule, le coude et la flexion du poignet suivent les axes de la CAO. Le cinquième actionneur entraîne les deux mors parallèles. Foxglove envoie les consignes et affiche les positions et le TCP. Le rendu 3D s’ouvre dans MuJoCo.

![Courbes des cinq articulations dans Foxglove à gauche et bras SO-100 à pince horizontale dans MuJoCo à droite](docs/foxglove-mujoco.png)

*Foxglove et MuJoCo pendant l’exécution d’une trajectoire ROS 2 de trois poses. Les courbes de cette capture sont en radians.*

## Démarrer sur Mac

Dans le dossier `simulation` de cette version, lancer `setup.command` une fois. Le script crée `.venv` et installe MuJoCo, NumPy et WebSockets. Python 3.12 à 3.14 convient. Si une `.venv` existe déjà dans le même dossier avec ces dépendances, lancer directement la démo.

```bash
bash setup.command
bash start_demo.command
```

La démo démarre depuis la pose initiale et anime les cinq actionneurs. Les mesures sont enregistrées dans `recordings/`. Fermer la fenêtre MuJoCo arrête la simulation. Pour démarrer à l’arrêt ou pour comparer avec les formes simples de la V1 :

```bash
.venv/bin/mjpython -m so100_sim.main
bash start_demo.command --model primitive
```

Les maillages CAO de l’assemblage constituent un jeu d’assets local. Pour les utiliser, copier `simulation/models/cad_meshes/` depuis le pack local `SO100_Simulation_CAO_V2.zip`, à côté de `models/so100_cad.xml`. MuJoCo choisit automatiquement le modèle CAO si tous ses STL sont présents. `--model cad` vérifie explicitement leur présence.

## Piloter depuis Foxglove en mode direct

1. Ouvrir une connexion **Foxglove WebSocket** sur `ws://127.0.0.1:8765`.
2. Dans **Raw Messages**, sélectionner `/so100/sim/state`. Dans **Plot**, ajouter par exemple `/so100/sim/state.shoulder_target_deg` et `/so100/sim/state.shoulder_position_deg`.
3. Dans **Publish**, sélectionner `/so100/sim/command`, type `so100.JointCommand`, encodage JSON si demandé. Les valeurs sont dans l’ordre base, épaule, coude, flexion du poignet, ouverture de pince. Une consigne valide prend la main sur la démo.

```json
{"position_deg":[20,-35,55,-10,18]}
```

## Piloter depuis ROS 2

La [procédure ROS 2](docs/ROS2.md) montre comment faire passer une trajectoire de Foxglove ou d’un script ROS 2 à MuJoCo et lire le retour des articulations. Le script `start_ros.command` utilise le modèle disponible et l’environnement Python existant.

## Vérifier sans fenêtre

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m so100_sim.main --headless --fast --seconds 12 --demo --no-bridge
```

Les positions et vitesses du bras sont simulées, avec les masses et inerties estimées. Les STL servent au rendu. Les contacts et la prise d’objet restent à modéliser pour la V2 CAO. Les plages, zéros et gains sont des paramètres virtuels. Consulter [la description de la CAO et des repères](docs/CAD_AND_HARDWARE.md) et [les vérifications](docs/TEST_REPORT.md).
