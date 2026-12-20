# SO-100 avec MoveIt 2, MuJoCo et Foxglove

Le Mac simule les cinq servos du modèle CAO. Le groupe `arm` utilise `base`, `shoulder`, `elbow` et `wrist`. Le cinquième servo maintient la pince à 18°. Les cinq articulations passives suivent la pince. La planification utilise les angles du [modèle du dépôt](../../robot_description/so100.urdf). Les plans du modèle SO-ARM100 à six axes ne sont pas compatibles.

**Simulation uniquement.** Aucun pilote moteur ni contrôleur ROS n’est lancé. L’exécution des trajectoires dans MoveIt est désactivée.

## Préparer le Mac

Depuis la racine du dépôt, avec les 32 STL locaux dans `simulation/models/cad_meshes/`. Conserver l’environnement Python existant s’il est déjà installé.

```bash
cd simulation
test -d .venv || python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r moveit2/requirements.txt
```

Toutes les commandes suivantes partent du dossier `simulation` avec cet environnement actif. Les maillages et les enregistrements qui en dérivent restent locaux. Un clone sans les STL ne suffit pas pour produire les scènes.

## Démo autonome

```bash
python moveit2/record.py
python moveit2/test_integration.py
```

Dans Foxglove, ouvrir `recordings/SO100_Studio.mcap`, puis importer [SO100_Studio.json](../../foxglove/SO100_Studio.json) dans le menu des layouts. L'escalier apparaît en premier. La ligne rouge indique le trajet direct bloqué, la verte le détour prévu et la jaune le mouvement simulé de la pince. La scène 3D est exprimée dans le repère monde à 25 Hz. Les positions, vitesses, erreurs et distances sont enregistrées à 50 Hz. La donnée `/so100/sim/state.planner` identifie la méthode utilisée.

La démo recherche localement un détour par interpolation polynomiale et décalage des angles. Pour la vue MuJoCo sur macOS, lancer `mjpython moveit2/obstacles.py --scene 2`. Les touches 1 à 4 changent la scène, R relance le mouvement, P met en pause et T masque les traces.

## Planifier sur la Raspberry Pi

La Pi doit déjà disposer de ROS 2 Lyrical, MoveIt 2 avec OMPL et KDL, et d’un accès SSH. Depuis le Mac, remplacer `user@robot.local` par son identifiant SSH.

```bash
bash moveit2/plan.sh user@robot.local 2
```

| Numéro | Obstacle |
| --- | --- |
| 1 | Cube |
| 2 | Escalier |
| 3 | Marteau en T |
| 4 | Mur en zigzag |

Le script génère les fichiers dans `recordings/so100_scene_2/`, actualise le dossier dédié `~/so100_scene_2/` sur la Pi et lance temporairement `move_group` sur le domaine ROS 88. Il demande un plan articulaire avec `GetMotionPlan`, récupère `plan.json` et simule les points horodatés. Ouvrir **`recordings/SO100_MoveIt.mcap`** avec le même layout après succès. En cas d’échec, un ancien MCAP éventuel reste inchangé. Aucun détour local ne remplace un plan refusé.

Pour rejouer le dernier plan récupéré sans SSH, utiliser `python moveit2/record.py --plan recordings/so100_scene_2/plan.json`. Pour diagnostiquer la Pi, lancer depuis son dossier de scène `source /opt/ros/lyrical/setup.bash && python3 run_pi.py`. Un seul lancement à la fois sur le domaine 88. Si la résolution mDNS échoue, utiliser l'adresse IP de la Pi.

## Portée des vérifications

- MoveIt utilise une boîte par pièce, un sol et des obstacles fixes élargis de 8 mm par face. Un changement de scène régénère le modèle. Certaines paires voisines et les contacts internes de la pince sont exclus du contrôle.
- Le départ et l’arrivée valent respectivement −62° et +62° pour la base. Les autres axes valent −36°, 59°, −15° et 18°. La vérification locale recharge les URDF, contrôle les deux poses et vérifie que le milieu du trajet direct rencontre chaque obstacle.
- Le Mac contrôle les noms, limites, vitesses moyennes par segment et horodatages avant interpolation linéaire et simulation dynamique. La distance affichée est échantillonnée entre les pièces mobiles et les obstacles. Les tests locaux utilisent une trajectoire synthétique pour vérifier l’import. La validation ROS de bout en bout nécessite la Pi.
- Les limites et contacts restent des approximations de simulation. Ces résultats ne valident aucun mouvement physique.
