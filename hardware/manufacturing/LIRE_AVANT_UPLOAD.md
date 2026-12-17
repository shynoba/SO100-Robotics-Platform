# SO-100 · Routage final

Export du PCB sauvegardé après les retouches manuelles. Pour un devis JLCPCB, importer le ZIP dans 01_Gerbers pour une carte 4 couches, 90 × 70 mm et 1,6 mm. Les trois variantes BOM/CPL utilisent les placements vérifiés de la R11d.

## Assemblage et coût

| Variante | Placements JLC | À monter localement | Codes Extended identifiés | Chargement Economic indicatif |
|---|---:|---:|---:|---:|
| A, montage complet | 119 | 0 | 30 | 92,10 USD |
| B, connecteurs à souder | 112 | 7 | 26 | 79,82 USD |
| C, CMS et montage local | 107 | 12 | 22 | 67,54 USD |

L'écart maximal de chargement A–C est de 24,56 USD aux tarifs publics, si toutes ces références Extended sont assujetties. Le total dépend du prix des composants, du port, des taxes, du montage traversant, de la catégorie réellement appliquée et du nombre de cartes. Comparer aussi Economic à Standard pour A et B. Les frais publiés ne suffisent pas à établir le devis le moins cher. Le prix indicatif de chargement ne comprend pas la référence inconnue C5883838. Confirmer sa disponibilité et celles du CH342F et des eFuses avant paiement.

La BOM identifie déjà 23 codes Basic et un Preferred. Les composants clés de la R11 restent dans la BOM complète, avec les mêmes références. Le CH342F n'a pas de substitution Basic directe validée. Garder les résistances de seuil, les eFuses, les shunts et les protections spécifiées. Les alternatives manuelles changent uniquement qui pose les pièces. En C, souder impérativement C10, F1, D10, D11 et U12 en plus des connecteurs, avec les polarités du schéma, avant d'alimenter la carte. Si ces pièces doivent être commandées à part, comparer leur coût livré. Pour un budget confirmé de 200 USD, viser 170 USD livré afin de garder 30 USD de marge.

## Contrôles de cette révision

Le PCB compte 1 227 segments, 461 vias et 134 empreintes. KiCad 10.0.8 relève zéro violation DRC/ERC, aucune liaison non routée ni différence entre le PCB et le schéma. Les quatre prises Kelvin passent le contrôle géométrique. Le plan de masse L2 est constitué d'une seule zone de cuivre remplie d'environ 5 774 mm².

Les 27 perçages Ø 0,30 mm sous les ouvertures de pâte de Q2, U14 et U15 figurent dans Controles/Vias_sous_pate_Final.csv. Faire confirmer leur traitement pour le montage assemblé. La revue de la R11d figure dans l'historique. La tenue électrique en charge et au freinage reste à mesurer sur prototype.

## Courant et limites

| Scénario par bras | Pic simulé au démarrage | Sortie modèle en régime établi |
|---|---:|---:|
| Charge équivalente 4 A et 236 µF | 4,32 A | 11,989 V |
| Charge équivalente 6 A et 236 µF | 6,32 A | 11,984 V |
| Charge équivalente 13,5 A et 236 µF | 8,13 A | 7,227 V |
| Charge équivalente 0,1 A et 2 351 µF | 3,38 A | 12,000 V |

Les bancs ngspice utilisent 12 V idéaux, un modèle comportemental de rampe et un limiteur idéal à 8,13 A. Les deux démarrages équivalents 6 A parfaitement synchronisés donneraient environ 12,64 A côté branches par addition des courants, hors logique. Ce n'est pas une mesure du bloc ni un modèle de moteur. En surcharge, le modèle maintient un état dissipant environ 39 W dans une eFuse, ce qui ne représente pas un régime utilisable.

La limite active publiée pour 182 Ω est 7,23–9,07 A par branche, 8,13 A typiques. Le seuil rapide de court-circuit est 2,1 fois ILIM, soit environ 17,1 A sur base typique. C'est un seuil de détection de défaut, pas un maximum transitoire garanti ni un courant disponible pour le bras. Le pic réel dépend des impédances et du délai de réaction. Le fusible amont 15 A suit sa courbe temps-courant. Cinq servos bloqués à 2,7 A demanderaient 13,5 A par bras à 12 V, soit 27 A pour deux bras. La carte limitera le courant avant ce régime. La tenue continue de la carte reste à mesurer.

Objectif d'essai de 5 A par bras et 10 A au total, alimentation des bras par J3/J4 avec signal et référence de masse via CN1/CN2. Qualifier le démarrage réel, la température, la chute de tension et les pics au freinage avant usage normal. La R11 reste un dossier de devis prototype, avec qualification électrique conditionnée aux essais.

Sources
- https://jlcpcb.com/help/article/pcb-assembly-price
- https://jlcpcb.com/help/article/pcb-assembly-faqs
- https://www.ti.com/lit/ds/symlink/tps25982.pdf
- https://ftservo.github.io/ftservo-wiki/en/products/models/st-3215-c018/main/
