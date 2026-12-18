# Commander le SO-100 avec ROS 2

MuJoCo reste sur le Mac et affiche le même bras CAO que la V2. Le Raspberry Pi, ou un conteneur Linux local, héberge le graphe ROS 2. Foxglove sert de panneau de commande. Il publie la consigne dans ROS 2, puis rosbridge la transmet à MuJoCo. La télémétrie prend le chemin inverse. Un script ROS 2 peut utiliser le même topic que Foxglove.

| Topic | Message | Utilisation |
| --- | --- | --- |
| `/so100/sim/trajectory` | `trajectory_msgs/msg/JointTrajectory` | Une pose ou une suite de poses articulaires |
| `/so100/sim/joint_states` | `sensor_msgs/msg/JointState` | Angles et vitesses simulés, publiés à 20 Hz |
| `/so100/sim/trajectory_status` | `std_msgs/msg/String` | Trajectoire reçue ou motif du rejet |

## Option A · Utiliser le Raspberry Pi déjà équipé de ROS 2

Sur le Pi, avec la distribution ROS 2 sélectionnée dans ton shell, installe les deux bridges si nécessaire.

```bash
source /opt/ros/lyrical/setup.bash
sudo apt install "ros-$ROS_DISTRO-rosbridge-server" "ros-$ROS_DISTRO-foxglove-bridge"
```

Sur le Mac, depuis la racine du dépôt, remplace `utilisateur@hote-du-pi` par la destination SSH que tu utilises déjà. La deuxième commande installe les deux redirections et lance les deux bridges sur le Pi. Garde ce terminal ouvert.

```bash
pi_ssh='utilisateur@hote-du-pi'
scp simulation/ros2/so100_sim.launch.xml simulation/ros2/demo_trajectory.json "$pi_ssh:"
ssh -t -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:9090:127.0.0.1:9090 -L 127.0.0.1:8765:127.0.0.1:8765 \
  "$pi_ssh" 'source /opt/ros/lyrical/setup.bash && ros2 launch "$HOME/so100_sim.launch.xml"'
```

Le lancement écoute sur l’interface locale du Pi. Les redirections rendent les deux ports accessibles à Foxglove et MuJoCo sur le Mac.

## Option B · Héberger ROS 2 sur le Mac via Docker

Avec Docker Desktop déjà démarré, depuis la racine du dépôt, ouvrir un terminal pour le conteneur. L’image utilise ROS 2 Jazzy et existe pour Apple Silicon.

```bash
docker compose -f simulation/ros2/compose.yaml up --build
```

## Tableau de bord Foxglove

Dans Foxglove, ouvrir **Layouts → Import from file…** et choisir [SO100_Foxglove_V2.json](../ros2/foxglove/SO100_Foxglove_V2.json). Sélectionner le layout importé sur la connexion Foxglove WebSocket locale `ws://127.0.0.1:8765`.

- **Pilotage** donne accès à la démo et au retour au départ. Le graphique affiche les angles simulés en degrés, et le panneau inférieur affiche le dernier retour de trajectoire.
- **Pose libre** affiche les plages du simulateur dans l’ordre des cinq axes et permet d’envoyer une consigne en radians. Les limites en radians sont arrondies vers l’intérieur de la plage. En cas de dépassement, le retour ROS indique le rejet de la trajectoire.

## Lancer MuJoCo et publier une consigne

1. Ferme la démo autonome si elle est encore ouverte, puis lance `bash simulation/start_ros.command` depuis la racine du dépôt. Le bras attend une consigne à sa pose CAO. Le terminal indique `ROS 2 : connexion rosbridge établie.` à la connexion.
2. Dans Foxglove Desktop, ouvre **Foxglove WebSocket** sur `ws://127.0.0.1:8765`. Ajoute un panneau **Publish**, sélectionne `/so100/sim/trajectory` et vérifie le type `trajectory_msgs/msg/JointTrajectory`. Colle le message de `simulation/ros2/demo_trajectory.json` puis publie. Le bras change de pose, referme la pince, puis revient à sa position de départ en environ six secondes.
3. Pour saisir une seule pose, garde un seul élément dans `points`. Les angles sont en radians et suivent `joint_names`. `time_from_start` indique le temps depuis la réception. Dans **Raw Messages**, sélectionne `/so100/sim/joint_states` pour lire les angles mesurés ou `/so100/sim/trajectory_status` pour lire le statut de la consigne.

Tu peux également publier depuis un terminal ROS 2 sur le Pi. Avec l’option Docker, ouvre ce terminal avec `docker compose -f simulation/ros2/compose.yaml exec ros2 bash`, puis utilise `/so100/demo_trajectory.json` comme chemin du fichier.

```bash
ros2 topic pub --once -w 1 /so100/sim/trajectory \
  trajectory_msgs/msg/JointTrajectory "$(cat "$HOME/demo_trajectory.json")"
```

La consigne doit nommer les cinq actionneurs une seule fois. Laisse l’horodatage du message à zéro et renseigne les positions et les temps des points. MuJoCo interpole entre les poses, conserve ses plafonds de vitesse et tient la dernière consigne. Si une nouvelle trajectoire arrive, elle démarre depuis la référence du moment où elle remplace la précédente. Les durées sont des cibles et le suivi reste déterminé par les gains, la gravité et les limites simulées.

Cette interface est réservée à la simulation. La commande porte sur les angles des articulations. Le calcul d’une trajectoire à partir d’une cible XYZ et son affichage dans RViz demandent une description ROS du bras et un planificateur.

Le trajet WebSocket jusqu’à MuJoCo a été testé avec un serveur de test qui émet les messages de rosbridge. L’exécution avec un vrai graphe ROS 2 et Foxglove reste à vérifier sur la machine qui les héberge.

[Documentation de rosbridge](https://github.com/RobotWebTools/rosbridge_suite/blob/ros2/ROSBRIDGE_PROTOCOL.md) · [Panneau Publish de Foxglove](https://docs.foxglove.dev/docs/visualization/panels/publish)

## Mesures du tableau de bord

| Source ROS | Mesure |
| --- | --- |
| `/so100/sim/joint_states` | Angles en rad, vitesses en rad/s, couples d’actionnement calculés par MuJoCo dans `effort` en N·m |
| `/so100/sim/tracking_error_deg` | Référence après limite de vitesse moins position simulée, en degrés pour chaque axe |
| `/so100/sim/timing` | `data[0]` durée planifiée en temps simulé, `data[1]` temps réel écoulé, `data[2]` fréquence de publication ROS, `data[3]` durée de la dernière pose stabilisée, si connue |

Le temps écoulé démarre quand MuJoCo prend la trajectoire en charge. La pose est stabilisée après le dernier point si les cinq écarts restent à ±2° et les cinq vitesses à ±5°/s pendant au moins 100 ms. Ce sont les critères d’affichage de la simulation. La fréquence en Hz est la moyenne des derniers intervalles de publication côté bridge. Les angles reçus par ROS sont convertis en degrés dans Foxglove.

Les courants, tensions et températures des servos viendront des lectures TTL du bras réel. La puissance, la tension et le courant de chaque branche équipée viendront des INA226. Les valeurs d’effort de MuJoCo décrivent le modèle mécanique, tandis que le couple réel demanderait une mesure ou une estimation étalonnée.
