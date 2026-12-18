# Limites des servos du SO-100

Le bras utilise cinq actionneurs STS3215‑C018. La [fiche Feetech](https://www.gotronic.fr/pj2-fiche-technique-sts3215-c018-39201-3838.pdf) donne un codeur monotour de 0 à 4095 ticks en mode position. Les butées utilisables dépendent du montage du bras et de la pince horizontale.

## Relever les plages du bras assemblé

Soutiens le bras et relève les positions au moyen de lectures seules avec le couple désactivé. Examine un axe à la fois et approche les extrémités de la course sans forcer. Arrête-toi avant une interférence mécanique ou une tension sur les câbles. Pour la pince, vérifie les limites avec les mors libres. Note l’ID et les deux extrémités en ticks. Les bornes décrivent une course sur un seul intervalle de lecture. Si l’axe passe par `4095 → 0` dans cette course, ajuste le montage ou la référence du codeur puis refais le relevé pour obtenir un intervalle continu.

Copie `firmware/servo_limits.example.json` vers `firmware/servo_limits.local.json` et renseigne chaque axe. `margin_ticks` retire une marge intérieure des deux côtés. Choisis cette marge d’après le jeu, les câbles et la répétabilité observée. Le modèle d’exemple laisse toutes les valeurs à renseigner.

```bash
python3 firmware/servo_limits.py firmware/servo_limits.local.json
```

La commande affiche les plages utilisables. Avec `--measured mesures.json --targets consignes.json`, elle contrôle aussi une pose mesurée et une pose demandée. Ces deux fichiers contiennent chacun les cinq clés `base`, `shoulder`, `elbow`, `wrist`, `gripper` et leurs positions en ticks. Le résultat mappe les IDs aux positions demandées. Au premier rejet, la sortie est vide et la commande renvoie un code d’erreur.

## Intégration matérielle

`ServoLimits.check_move()` est le point de contrôle prévu avant l’envoi à la carte TTL. Le futur driver doit utiliser un relevé de position récent, vérifier le mode position et appeler ce contrôle avant chaque envoi, après conversion des angles ROS en ticks. Le script s’exécute hors matériel. Les vitesses, les efforts et les collisions entre articulations demandent des vérifications séparées. Voir aussi la [calibration du SO-101](https://huggingface.co/docs/lerobot/fr/so101#calibrer) pour le principe général du relevé.
