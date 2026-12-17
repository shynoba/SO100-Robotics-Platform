# SO-100 R11d · Revue du PCB

La R11d corrige deux chevauchements entre les perçages et le pochoir, près de C47 et C48, et rapproche le retour de masse de la transition USB D+ côté connecteur. Le PCB peut servir à chiffrer un prototype. Pour la production assemblée, faire confirmer le traitement des vias sous pâte. L’impédance USB, la tenue thermique et le comportement des bras au freinage restent à qualifier.

## Corrections appliquées

| Zone | Correction | Contrôle |
|---|---|---|
| C47 et C48 | Deux vias 12V_PROT déplacés de 0,12 mm en X et de 0,15 mm en Y | Le bord des deux perçages Ø 0,40 mm est hors des ouvertures de pâte. Le diamètre et le nombre de vias 12V_PROT sont conservés. |
| USBC1 | Un via GND Ø 0,60 mm, perçage Ø 0,30 mm, ajouté près du via D+ | Écart centre à centre ramené de 4,39 à 0,76 mm. Le plan de référence reste continu. |
| D12 | Reprise de la R11c vérifiée sur les deux couches de routage | OVP_N et EN_A rejoignent le centre de leurs vias. |
| Production | Gerbers, perçages et vues de cuivre exportés depuis le PCB final | Ensemble complet et aligné. Les trois jeux BOM/CPL restent applicables aux mêmes placements. |

## Points ouverts et conséquences

| Point | État | Déclencheur de validation |
|---|---|---|
| Vias dans les ouvertures de pâte | 27 perçages Ø 0,30 mm recoupent la pâte sous Q2, U14 et U15. Le cuivre peut aspirer de la brasure pendant la refusion. Le fichier CSV liste précisément ces vias dans le repère du PCB et dans celui du fichier de perçage. | Demander à JLCPCB de confirmer le remplissage et le recouvrement par cuivre de ces vias, ainsi que l’impact sur le prix. Faire approuver l’aperçu de fabrication correspondant. |
| USB D+/D− | Les pistes font environ 20,29 mm et 18,03 mm, soit 2,26 mm d’écart sur la somme des segments. Le tracé se sépare autour des transitions et de la protection ESD. Une différence de longueur seule ne caractérise pas l’impédance. | Valider l’énumération dans les deux orientations du connecteur. La conformité d’impédance exige l’empilage retenu et une paire routée avec des géométries spécifiées. |
| Courant et échauffement | Les quatre prises Kelvin passent le contrôle d’isolement géométrique. Les traces, zones et vias répartissent le courant entre couches, avec des sections locales autour du MOSFET, des eFuses et des connecteurs. Le score de l’analyse thermique ne couvre pas les eFuses en charge. | Mesurer température et chute de tension à 5 A par branche, puis simultanément, et relever les pointes au démarrage. Employer J3/J4 pour la puissance des bras selon le câblage évalué dans la revue électrique. |
| Coupure de surtension et freinage | Le seuil OVP est calculé à 12,321 V nominalement. La revue électrique estime une plage de 12,169 à 12,473 V. L’énergie réinjectée au freinage dépend des servos, du faisceau et de la capacité du bloc à absorber du courant. | Mesurer la tension réelle du bloc et le pic au freinage. Dimensionner une absorption de l’énergie si ces mesures l’exigent. |
| Vérifications fournisseur | Trois connecteurs sont proches du contour, dont l’USB-C prévu en bord de carte. L’écart d’enveloppe coté des borniers et la disponibilité de toutes les références demandent une vérification fabricant. | Contrôler le modèle mécanique, les rotations et polarités de l’aperçu d’assemblage, et les stocks au devis. |

## Résultats contrôlés

- KiCad 10.0.8 après remplissage des zones. DRC et ERC à zéro, aucune liaison non routée ni différence PCB–schéma. Le contrôle de centrage piste–via est actif. Les règles administratives et d’empreintes ignorées sont listées dans le JSON du DRC.
- PCB de 90 × 70 mm. 134 empreintes, 1 089 segments, 437 vias. Aucune piste en L2. Un seul polygone GND rempli sur L2, d’environ 5 772 mm². Aucun coude libre aigu ou à 90° entre deux segments. Les branchements, sorties de pads et entrées de via sont traités à part dans le rapport d’angles.
- 188 associations broche–net sur 20 circuits intégrés ou transistors comparées au relevé des tables constructeur de la revue électrique. Aucun écart au niveau des empreintes. Couvre notamment les eFuses, INA226, le convertisseur buck, le MOSFET et le pont USB. Les tolérances des empreintes et la compatibilité des substitutions fournisseur ne sont pas toutes qualifiées.
- Les alertes automatiques de pull-up I²C et d’adresses dupliquées ont été vérifiées. R15 et R16 relient SDA et SCL à 3V3_MON. U4 et U6 ont A1 à GND et A0 respectivement à GND et VS, soit 0x40 et 0x41. EN_A et EN_B ont des réseaux de pilotage et de pull-down présents dans le schéma.
- L’analyse EMC signale des retours moins directs sur certains signaux de commande, ainsi que LCD_CLK près du bord. Il s’agit d’indicateurs géométriques. La proximité du cuivre, le bruit réel et la compatibilité électromagnétique demandent une mesure.
- Les quatre bancs eFuse comportementaux ont été rejoués. À 6 A et 236 µF, le modèle donne 6,32 A au pic et 11,984 V en régime établi. Ces bancs modélisent la rampe et la limitation et ne représentent ni la thermique de la puce ni les servos réels. Le reste des simulations électriques d’origine figure dans l’historique.
- Les dossiers historiques conservent les rapports antérieurs. La vérification de cycle de vie, les essais de puissance et la réception du prototype restent ouverts.

## Sources constructeur

- JLCPCB, traitement des vias et conditions de remplissage. https://jlcpcb.com/help/article/pcb-via-covering
- JLCPCB, calcul d’impédance et choix de l’empilage. https://jlcpcb.com/pcb-impedance-calculator
- Texas Instruments, TPS25982 et recommandation de raccordement des pastilles exposées. https://www.ti.com/lit/ds/symlink/tps25982.pdf
- Texas Instruments, table d’adresses INA226. https://www.ti.com/lit/ds/symlink/ina226.pdf
