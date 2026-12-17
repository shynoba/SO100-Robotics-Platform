# SO100 R11 — simulations et revue électrique

10 décembre 2026. **Statut : fonctionnement « plug and play » non qualifié ; clôturer les points de puissance et de freinage avant une commande définitive.**

Projet examiné : R11 quatre couches, PCB SHA-256 `fd3170681bdad0fb97dce8acf6eb7c8ebac02cf4c1fb25c9e383a27e9ed9a44b`.
Profil confirmé par Benjamin : deux bras, cinq STS3215-C018 12 V par bras ; alimentation URAQT LED 12 V / 200 W à tension constante. La référence commerciale seule ne fournit ni modèle dynamique, ni tolérance garantie, ni capacité d'absorption d'énergie de freinage.

## Décision de revue

La logique de commande et les sous-circuits testés ne révèlent pas d'erreur de connexion parmi les points contrôlés. Le DRC/ERC sans violation de R11 reste valable. Les simulations montrent cependant des limites que la qualité du routage ne résout pas.

| Priorité | Point | Résultat et action requise |
|---|---|---|
| Bloquant pour un fonctionnement garanti | Freinage régénératif | Les TVS et le condensateur d'entrée ne constituent pas une absorption contrôlée de l'énergie des moteurs. Dimensionner et tester une absorption active ou une source explicitement prévue pour ce retour d'énergie. |
| Bloquant pour cinq servos alimentés par un seul petit port | CN1/CN2 : 3 A/contact | Cinq servos à leur courant nominal totalisent 4,5 A/bras. Distribuer la puissance via J3/J4 et un faisceau réparti ; ne pas faire passer ce courant dans un seul contact CN1/CN2 ni dans un seul petit contact de la chaîne. |
| À fermer avec le bloc réel | Marge du seuil OVP | Coupure nominale 12,321 V ; enveloppe calculée 12,169–12,473 V. Un bloc délivrant 12,6 V ferait couper les branches. La tolérance et les transitoires réels du bloc URAQT ne sont pas documentés ici. |
| Validation matérielle nécessaire | Démarrage, limites et thermique | Les modèles constructeurs reçus pour le buck et l'eFuse sont chiffrés. Leurs transitoires complets, la stabilité de boucle et la SOA/thermique ne sont pas validés par les équivalents comportementaux. |
| Mise en service nécessaire | Firmware et STOP | Le XIAO doit être programmé et les contacts STOP fermés pour autoriser les branches. Ni l'énumération USB, ni les réponses de vrais servos, ni les écrans n'ont été testés sur matériel. |

Aucune modification de valeur ou de routage n'a été appliquée pendant cette revue. Les fichiers de fabrication restent ceux de R11 ; le présent statut électrique remplace toute interprétation « prêt à brancher » tirée des seuls contrôles géométriques.

## Ce qui a réellement été exécuté

Moteur : **ngspice 45.2**, bibliothèque partagée fournie avec KiCad. Un adaptateur batch local a été créé et validé sur un diviseur indépendant 12 V → 6 V. Aucun logiciel global ni licence commerciale n'a été installé.

| Ensemble | Nombre | Portée |
|---|---:|---|
| Bancs automatiques, composants réellement assemblés | 24 | 21 critères satisfaits, 3 mesures indicatives ; exactitude des sous-circuits idéalisés, pas qualification globale |
| Bancs ciblés sur le circuit et cas limites | 44 | 32 satisfont les critères choisis, 12 dépassent au moins un critère de stress ; voir interprétation ci-dessous |
| Démarrage/charge eFuse comportemental | 4 | Mesures de tension/courant/puissance, sans verdict de tenue thermique |
| **Bancs SPICE distincts retenus** | **72** | Journaux, circuits et résultats conservés |
| Réexécutions automatiques demandées avec parasitiques | 24 | Pas d'injection par l'outil pour les filtres classés `RC-network` ; ces répétitions ne constituent pas 24 validations RLC |
| Matrice logique idéale | 64 états | Énumération fonctionnelle USB, 12 V, PG, TNOW et données ; pas une simulation de firmware |
| Tirages de tolérances OVP | 100 000 | Calcul numérique reproductible uniforme, graine 42 ; pas 100 000 simulations SPICE |

Les quatre condensateurs DNP C43/C44/C45/C46 ont été retirés d'une vue de simulation séparée. Le schéma KiCad livré est inchangé. Cela évite de simuler à tort les 100 µF optionnels comme s'ils étaient montés.

Les conclusions suivent la fidélité des modèles : un « pass » d'un diviseur isolé valide son rapport ; un modèle comportemental d'eFuse ne valide pas la puce, son échauffement ou son délai réel de protection.

## Alimentation 12 V et courant des servos

La fiche Feetech ST-3215-C018 A/0 donne 0,9 A au point de charge nominale et 2,7 A ±10 % au blocage, à 12 V. Cinq servos représentent donc 4,5 A/bras au point nominal et 13,5 A/bras au blocage. Deux bras représentent 9 A et 27 A respectivement, sans l'électronique auxiliaire.

200 W / 12 V = 16,67 A théoriques. Cela ne constitue pas un essai du bloc URAQT, ni une garantie de fonctionnement continu à cette puissance dans son montage. Le fusible principal 15 A et les limites des branches restent des contraintes supplémentaires. L'ensemble ne peut pas fournir 27 A continus à 12 V à partir d'une source de 200 W.

Les TPS259824L sont des **limiteurs actifs**, et non la variante coupe-circuit instantané. Avec R21/R28 = 182 Ω : 8,13 A typiques, 7,23 à 9,07 A sur la plage de température publiée. ITIMER ouvert donne la réponse la plus rapide ; RETRY_DLY à GND configure le verrouillage après défaut. Une surcharge persistante peut d'abord provoquer limitation, chute de tension et dissipation, puis arrêt thermique ; ce n'est pas simplement un relais qui coupe net à 8 A.

Le modèle comportemental emploie la limite typique 8,13 A, Ron = 2,7 mΩ, un délai prescrit 2,1 ms et une rampe 1,394 V/ms issus du réglage 3,3 nF et des valeurs typiques. Il ignore les délais de limitation, le fast-trip, les dérives et la SOA/thermique : ses pics ne doivent pas être lus comme une protection garantie.

| Charge résistive équivalente à 12 V | Sortie en régime établi simulée | Courant simulé | Dissipation eFuse simulée |
|---|---:|---:|---:|
| 4 A | 11,989 V | 3,996 A | 0,043 W |
| 6 A | 11,984 V | 5,992 A | 0,097 W |
| 13,5 A demandés | 7,227 V | 8,130 A | 38,807 W |

Le troisième cas dépasse l'enveloppe d'utilisation : 39 W ne peuvent pas être dissipés durablement par ce composant dans ce montage. Le modèle sans thermique continue artificiellement ; la vraie puce est censée se protéger. Les servos réels ne sont pas de simples résistances : leur commande de moteur peut modifier cette réponse.

Les balayages de CdVdt donnent environ 0,551 à 2,131 V/ms pour 2–6,33 µA et un condensateur 3,3 nF ±10 %, avant dérive par polarisation. La capacité interne des cinq servos est inconnue. Les cas 236 µF et 2 351 µF utilisés sont des hypothèses de charge, pas des mesures des servos. Ils montrent pourquoi il faut vérifier le démarrage chargé et la SOA ; ajouter de gros condensateurs au hasard ne résout pas ce point.

## Freinage régénératif : résultat principal

Le modèle de stress regroupe un bus à 12 V, une source fournissant au maximum 16 A mais n'absorbant pas de courant, une capacité totale balayée et une TVS simplifiée. La source n'est pas un modèle constructeur du bloc URAQT. Les sorties et l'entrée sont regroupées ; le partage réel dépend des eFuses, des chemins inverses et des câbles. Les tensions ne prédisent donc pas exactement celles du PCB réel.

Cette simplification peut être optimiste sur la capacité disponible côté servos, notamment après coupure de l'eFuse. Elle suffit à montrer que la seule capacité et une TVS non régulée ne garantissent pas la tension.

| Capacité totale supposée | Retour d'énergie imposé | Pic simulé sans absorption active |
|---|---|---:|
| 470 µF | 1 A pendant 1 ms | 14,10 V |
| 470 µF | 1 A pendant 5 ms | 14,65 V |
| 470 µF | 5 A pendant 10 ms | 15,65 V |
| 1 470 µF | 1 A pendant 1 ms | 12,67 V |
| 5 470 µF | 1 A pendant 5 ms | 12,90 V |
| 5 470 µF | 5 A pendant 10 ms | 15,64 V |

Le wiki Feetech actuel annonce 9–12,6 V, alors que le PDF A/0 plus ancien indique 4–14 V et une protection au-delà de 14 V. Cette divergence n'est pas résolue pour les exemplaires réels. La revue retient **12,6 V comme limite conservatrice**, tout en conservant séparément le critère 14 V dans les résultats. Huit des neuf scénarios sans absorbeur dépassent 12,6 V dans ce modèle.

470 µF ne peuvent absorber que 3,47 mJ entre 12 et 12,6 V, et 12,22 mJ entre 12 et 14 V : E = ½C(V₂²−V₁²). Une petite énergie mécanique retournée peut suffire à dépasser cette capacité. Le condensateur d'entrée ne remplace pas un circuit de freinage.

Une **contre-mesure idéale**, absente de R11, a été simulée à 12,4 V. Elle maintient le rail sous 12,6 V dans ces hypothèses. Elle n'inclut ni transistor réel, ni résistance de freinage, ni délai, ni SOA, ni dissipation, ni défaut : elle montre l'intérêt d'une absorption active, mais ne valide pas un futur circuit.

Pour le seul cas d'essai 5 A / 10 ms autour de 12,4 V, l'absorbeur doit dissiper environ 62 W et 0,62 J pendant l'impulsion. Ce n'est pas un dimensionnement final : l'énergie et le cycle réels des bras restent inconnus. L'emplacement du circuit doit être étudié par rapport aux eFuses et à leurs chemins inverses ; un module placé à l'entrée n'est pas automatiquement équivalent à une limitation au niveau de chaque sortie.

## OVP et commande STOP

R41 = 301 kΩ et R42 = 10,1 kΩ donnent Vtrip = 0,4 × (1 + 301/10,1) = 12,3208 V. La simulation comportementale donne 12,3208 V à la coupure et environ 12,1517 V au retour avec l'hystérésis typique de 5,5 mV à l'entrée du comparateur.

Enveloppe calculée avec résistances 0,1 %, référence 1 % et courant d'entrée ±15 nA : 12,1695 à 12,4726 V. Le balayage uniforme de 100 000 tirages donne 12,1720 à 12,4704 V ; il ne remplace pas les coins déterministes. Les dérives différentielles des résistances avec la température ne sont pas ajoutées à cette enveloppe.

Un essai à 12,6 V coupe correctement les deux EN dans le modèle actuel. C'est cohérent avec le circuit, mais potentiellement gênant si la tension normale réelle du bloc est aussi haute. Aucune tolérance ±5 % n'est attribuée au bloc URAQT : 12,6 V est un scénario, pas une mesure de ce produit.

La tension du bloc doit être contrôlée à vide, en charge et au démarrage sur sa sortie 12 V. Le seuil ne doit pas être relevé automatiquement : il faut coordonner la plage réellement autorisée des servos, la source et le circuit d'absorption de freinage.

Les bancs de commande donnent environ 2,973 V sur EN en marche, 1 mV après ouverture d'un STOP, et 0,539 V lorsque l'OVP force les deux branches à l'arrêt. Les diodes sont des modèles équivalents ; les bornes constructeur restent à respecter. Les bancs statiques ne valident pas les retards de propagation, les surtensions rapides ou le comportement thermique.

J2 impose un contact fermé 1–2 pour A et 3–4 pour B. Une carte sans contacts ou cavaliers de mise en service ne doit donc pas alimenter les servos. Le firmware doit établir les sorties EN à l'état bas pendant l'initialisation, puis ne permettre l'activation qu'après vérification des mesures et du STOP.

## Mesure de courant et bus I²C

Les réseaux R33/R34/C33 et R35/R36/C34 sont différentiels : deux résistances de 10 Ω et un condensateur de 100 nF entre les entrées. Leur coupure nominale est **79,577 kHz**, et non 159 kHz. L'outil automatique traite chaque bras comme un RC isolé ; ses « pass » à 159 kHz ne valident pas ce filtre réel.

Le banc différentiel donne 79,577 kHz ; balayages R ±1 % et C ±20 % : 65,658 à 100,477 kHz. Le cas avec résistance totale estimée des pistes (0,010183 + 0,012948 Ω) donne environ 79,486 kHz. Il utilise la somme R des deux bras ; il ne simule ni couplage ni champ électromagnétique.

Un échelon de courant 0 → 8 A produit +16 mV et se stabilise à moins de 1 % en 10 µs dans le modèle passif. Les deux INA226 sont configurés par câblage aux adresses 0x40 et 0x41. Avec un shunt de 2 mΩ et un LSB de courant choisi de 1 mA, CAL = 2560 (0x0A00). Il s'agit d'une configuration à programmer, pas d'un état déjà chargé dans les puces.

L'offset maximal publié de 10 µV représente 5 mA sur 2 mΩ à 25 °C ; le LSB choisi de 1 mA ne signifie donc pas une précision absolue de 1 mA. Ajouter les erreurs du shunt, de gain et de température et effectuer une calibration matérielle.

Les résistances I²C 4,7 kΩ donnent des temps de montée simulés d'environ 119, 199, 398 et 796 ns pour 30, 50, 100 et 200 pF. À 100 kHz, ces quatre cas respectent le critère 1 µs. À 400 kHz, les cas 100/200 pF dépassent 300 ns. La capacité réelle n'est pas mesurée : **100 kHz est le réglage initial proposé**, sans changement matériel. Le filtrage différentiel suit les recommandations INA226 (≤10 Ω, 0,1–1 µF).

## Deux bus TTL, PG et séquences d'alimentation

La matrice idéale de 64 états vérifie l'intention : émission par TNOW, réception hors émission et isolation DATA liée au PG quand la logique USB est alimentée. Une alimentation USB absente ou une branche non valide ne commande pas le bus dans ce modèle. Cela ne simule pas le firmware WCH, l'énumération USB ou le microcontrôleur des servos.

Le câblage CH342F de TNOW0/TNOW1, les résistances de sélection 4,7 kΩ et les polarités OE des buffers sont concordants avec les tables de broches consultées. Les commutateurs et buffers sélectionnés disposent de fonctions de protection en absence d'alimentation ; leur comportement transitoire réel reste à vérifier avec les deux alimentations dans tous les ordres.

Avec le modèle résistif déclaré du pilote (23 Ω + 33 Ω et commutateur 10 Ω), le bus est à 0,179 V au niveau bas et 2,909 V au niveau haut. Ce résultat dépend du modèle de résistance de sortie et ne constitue pas une garantie constructeur sur tous les coins.

Un bus relâché remonte par 2,2 kΩ : délai simulé pour atteindre 2 V d'environ 0,256 µs à 125 pF, 1,020 µs à 500 pF et 2,040 µs à 1 nF. Les deux derniers cas dépassent un demi-bit à 1 Mbit/s dans ce **scénario de ligne haute impédance**. Les bits UART normalement pilotés en push-pull et le bit de stop haut ne sont pas limités de cette manière ; ces tests ne prouvent pas à eux seuls une impossibilité de communiquer à 1 Mbit/s. Câbles et réponses réelles doivent être mesurés.

Le test de PG haut utilise la fuite eFuse 1,7 µA, 0,5 µA d'entrée logique et une hypothèse MCU de 0,05 µA : il donne au moins 2,505 V pour une source MON de 3 V. La comparaison à VT+ max 2,29 V est celle de la table AUP1G14 à VCC = 3 V ; ce n'est pas une garantie complète pour toutes les combinaisons des deux rails. PG bas hors alimentation est spécifié ≤0,786 V au courant d'essai 26 µA ; les pull-up 220 kΩ doivent rester faiblement chargées.

**Aucun pull-up/pull-down interne ne doit être activé sur PG_A.** Les marges doivent être vérifiées sur les rails réels et durant le boot. PG_B est disponible sur TP2, sans entrée dédiée du XIAO dans R11 ; sa surveillance logicielle ne doit pas être supposée identique à PG_A.

## Buck 12 V → 5 V, rails et thermique

Le rapport de retour 75 kΩ / 10 kΩ et la référence nominale 0,596 V donnent 5,066 V avant D5. Avec Vref 0,581–0,611 V et résistances 1 % : 4,852 à 5,286 V, avant charge, diode, dérive et dynamique. Les codes C23242/C25804 correspondent aux résistances 75 kΩ/10 kΩ 1 % dans les fiches fournisseur consultées.

Le condensateur de bootstrap 100 nF est entre BOOT et SW. Le transistor d'inversion de polarité Q2 a ses sources côté 12V_PROT, ses drains côté 12V_FUSED et sa grille protégée par la Zener. La table de broches et le drain exposé sont cohérents avec Si7145DP. Le calcul de perte de conduction à 25 °C est de 0,585 W à 15 A avec Rds max 2,6 mΩ ; cela ne prédit pas la température du PCB.

Les enveloppes thermiques fournies emploient des résistances thermiques de référence et des hypothèses explicites ; aucun solveur thermique 3D ni modèle validé du PCB n'a été exécuté. Les jonctions, les shunts, les bornes, les pistes/vias et les fils doivent être contrôlés en charge. La température à 16 A continus n'est pas validée.

Le modèle TI téléchargé pour TPS54202 contient `$CDNENCSTART`, malgré le libellé « unencrypted » de la page produit. Ngspice a refusé le bloc chiffré. L'autre archive RevC reçue contient aussi ce marquage. Le modèle TPS259824L reçu est également chiffré PSpice. Aucun déchiffrement n'a été tenté et aucun résultat de ces puces n'est présenté comme une simulation constructeur réussie. Stabilité de boucle, startup complet, fast-trip, thermique/SOA et protections internes restent des lacunes de simulation.

## Audit des broches et couverture

20 références actives (circuits intégrés et MOSFET) et 188 connexions attendues ont été confrontées aux tables de broches fabricant et au schéma : aucune différence dans ces contrôles. Le CSV indique la base de preuve par référence. Les 1 145 vérifications structurelles R11 couvrent séparément la cohérence interne de tous les pads/nets.

Cela ne certifie pas les tolérances mécaniques de chaque empreinte, toutes les polarités de composants passifs, l'orientation CPL chez l'assembleur, le stock ou la variante réellement livrée. U10 est un connecteur et U12 une TVS ; leur classement automatique comme circuits intégrés n'est pas une preuve de défaut de découplage.

## Corrections et conditions concrètes pour la suite

1. Définir et valider l'absorption de freinage : énergie par mouvement et par bras, tension admissible confirmée, dissipation moyenne/de pointe, emplacement par rapport aux eFuses, SOA et comportement en défaut. Le modèle d'absorbeur idéal livré est une étude, pas un circuit à commander.
2. Distribuer la puissance des cinq servos par les borniers J3/J4 et un faisceau adapté à chaque branche. Les contacts CN1/CN2 ne sont pas dimensionnés pour porter seuls 4,5 A nominaux ou 13,5 A de blocage. Limiter ou protéger tout départ qui reste câblé par un contact 3 A.
3. Vérifier la tension réelle du bloc URAQT, y compris au démarrage, aux changements de charge et au freinage. Coordonner ensuite l'OVP et l'absorbeur avec la plage autorisée des servos. Le seuil ne doit pas être modifié uniquement pour faire passer un scénario arbitraire.
4. Programmer le profil de mise en service joint : EN bas au boot, STOP vérifié, I²C à 100 kHz, INA calibrés, PG_A sans pulls internes, activation explicite et traitement des défauts sans redémarrage de mouvement automatique.
5. Réaliser les essais matériels avant de qualifier « plug and play ». Les bancs SPICE ne remplacent pas cette étape.

## Câblage de puissance à documenter

| Raccord | Fonction |
|---|---|
| J1.1 / J1.2 | Entrée +12 V / GND du bloc |
| J3.1 / J3.2 | +12 V protégé et mesuré / GND pour la distribution du bras A |
| J4.1 / J4.2 | +12 V protégé et mesuré / GND pour la distribution du bras B |
| CN1.3 / CN2.3 | DATA A / DATA B |
| CN1.1 / CN2.1 | Référence GND ; garder les retours de puissance dans le faisceau dimensionné |
| CN1.2 / CN2.2 | +12 V, capacité limitée à 3 A/contact ; ne pas y faire passer le courant total du bras |
| J2.1–2 / J2.3–4 | Contacts STOP fermés requis pour autoriser A / B |

L'injection doit être répartie pour que le courant des cinq servos ne traverse pas un seul petit contact intermédiaire. Les deux rails DATA sont indépendants ; les masses de la carte sont communes.

## Essais matériels requis, non réalisés ici

- Mise sous tension à courant limité sans servo : rails, consommation, polarités, absence d'échauffement anormal.
- Ordres d'alimentation : USB seul, 12 V seul, deux ordres de branchement, coupures ; vérifier qu'une branche coupée ne soit pas alimentée par DATA.
- STOP A/B, OVP sur alimentation de laboratoire contrôlée et traitement du défaut, sorties EN et PG à l'oscilloscope.
- Charge électronique progressive par branche puis commune ; chute de tension, température, limitation et récupération. Ne pas utiliser des moteurs bloqués comme première charge d'essai.
- Démarrage avec la vraie capacité et le vrai faisceau des cinq servos, d'abord sans commande de mouvement.
- Première communication d'un servo puis cinq par bus ; adresses/ID, émission/réception, absence d'écho intempestif, retour PG et erreurs.
- Freinage encadré avec mesure simultanée de la tension de chaque sortie et de l'entrée ; validation de l'absorbeur avant des mouvements chargés.
- Écran et firmware réels : le modèle exact de l'écran n'a pas été fourni, son protocole et sa consommation ne sont pas simulés.

## Reproduction et limites des fichiers

Voir SIMULATIONS/README_REPRODUCTION.md : netlists, logs, résultats JSON/CSV et scripts. Les fichiers chiffrés TI et les PDF tiers ne sont pas redistribués ; leurs URL et empreintes sont enregistrées. Les chemins absolus dans certains decks enregistrent le lieu d'exécution d'origine ; les scripts ciblés régénèrent les bancs dans leur dossier courant.

Le générateur automatique de parasitiques supposait initialement 35 µm partout et des noms de nets différents du schéma. Les données sont corrigées à 15,2 µm sur les couches internes et les alias racine normalisés. L'outil n'insère cependant les parasitiques que sur les cas reconnus comme `low-pass`, alors que les cinq filtres détectés ici sont `RC-network`. Le banc différentiel manuel avec R de pistes est la vérification effective correspondante. Ces sommes de résistances par net incluent les branches ; elles ne sont pas une extraction de chute de tension de tout le réseau de puissance.

## Sources principales

- TI TPS54202 : https://www.ti.com/lit/ds/symlink/tps54202.pdf ; tables de broches/référence et modèle https://www.ti.com/product/TPS54202.
- TI TPS25982 : https://www.ti.com/lit/ds/symlink/tps25982.pdf ; p5–6 broches, p9–10 limites, p24–26 limiteur actif, p15–16 thermique typique ; modèle https://www.ti.com/product/TPS25982.
- TI INA226 : https://www.ti.com/lit/ds/symlink/ina226.pdf ; p3 brochage, p5 précision, p14 filtre, registres de calibration/adressage.
- TI TPS3700 : https://www.ti.com/lit/ds/symlink/tps3700.pdf ; p4 fonctions, p6 seuils et hystérésis.
- TI logique : SN74AUP1G14, SN74CB3T1G125, SN74LVC1G125/126 et TPD4E1U06, fiches dans le manifeste du projet.
- WCH CH342 : fiche déjà collectée, p2–3 brochage et p5 configuration half-duplex ; https://datasheet.lcsc.com/datasheet/pdf/7f27ff9550bdd2b424d8351b0108d136.pdf?productCode=C2841530.
- Seeed XIAO : https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32C6/XIAO_ESP32_C6_v1.0_SCH_260114.pdf, p4–5.
- Vishay Si7145DP : https://www.vishay.com/docs/64814/si7145dp.pdf.
- Feetech ST-3215-C018 A/0 : https://www.feetechrc.com/Data/feetechrc/upload/file/20240507/6385067068652648096680943.pdf, p3 courant et tension, p5 protections ; valeurs ±10 %.
- Wiki Feetech : https://ftservo.github.io/ftservo-wiki/en/products/models/st-3215-c018/main/, plage publiée 9–12,6 V ; divergence avec le PDF conservée explicitement.
- Molex : https://www.molex.com/en-us/products/part-detail/22035035, 3 A/contact et pas 2,5 mm.
- NXP UM10204 : spécification I²C, limites de temps de montée Standard/Fast-mode ; https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/other/18306/1/UM10204_I2CSpec.pdf.

Aucun prototype n'a été alimenté pendant cette session, aucun firmware n'a été flashé et aucune commande ni aucun message à Willy n'a été envoyé.
