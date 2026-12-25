# Export PiVision 8 · 25 décembre 2026

Sur Mac M3, Python 3.13, entraînement CPU de YOLO26n pendant une époque à 320 px sur six images synthétiques, puis export NCNN aux trois formats. Contrôle de la forme des tenseurs et lecture par le détecteur local de PiVision. Cet essai vérifie le transfert de format. Il reste à mesurer la précision sur de vrais objets, le fonctionnement du tunnel et la cadence sur le Raspberry Pi. Les essais HTTP d’octobre ci-dessous concernent la version antérieure.

# Ce qui a été vérifié

Validation effectuée le 11 octobre 2026 sur le Mac, avec Python 3.13, Ultralytics 8.4.175 et PyTorch 2.14.1. Les versions des dépendances directes installées figurent dans `requirements-tested.txt`.

## Application et échanges locaux

**24 tests automatisés réussis** : 13 pour le serveur Mac et le pont Mac → compagnon, 11 pour le compagnon Pi. Ils couvrent notamment la persistance, les données YOLO, la protection par jeton, les échanges HTTP, les limites et chemins d'archives, et la conservation du modèle précédent après un transfert refusé.

Le pont est testé avec deux serveurs réellement lancés sur le Mac. Une capture conserve les octets et les dimensions originales d'un JPEG de 37 × 23 pixels. Les archives de ces tests de transport contiennent des poids factices, explicitement séparés des essais du moteur YOLO.

Dans le navigateur, le parcours a été essayé : démarrage, import de deux PNG de 800 × 500 pixels, dessin et déplacement d'une boîte, annuler / rétablir, validation d'une image avec objet et d'une image vide, puis rechargement confirmant la persistance.

## Moteur YOLO et conversion

Un essai du moteur réel a utilisé **six images synthétiques**, YOLO26 nano, une époque, une taille de 128 pixels et le CPU. Il a produit `best.pt` et les mesures CSV réelles. L'appel de prédiction a abouti, sans boîte détectée ; le mAP obtenu est de 0. La conversion des poids en NCNN a également réussi.

Cet essai vérifie que les étapes s'exécutent avec le moteur installé. La qualité de reconnaissance doit être évaluée avec tes objets, tes annotations et des scènes indépendantes ; ce petit jeu synthétique ne permet pas de l'estimer.

## Vérifications avec le matériel à effectuer

Les caméras réelles, la connexion à un Raspberry physique et l'inférence sur ce Raspberry demandent un essai avec ton installation. Le temps mesuré pendant une prédiction sur le Mac ne prédit pas la vitesse sur le Pi. Aucun débit d'images, aucune précision de détection et aucune performance du robot ne sont promis.

Le transfert de modèle stocke une version sur le Pi. L'activation de l'inférence et son raccordement au programme du bras restent des actions distinctes.

## Vérifications complémentaires

- Photos orientées EXIF : rotation et miroir normalisés, dimensions et pixels cohérents ; test dédié réussi.
- Interface vérifiée à 1280 × 900 et à 390 × 844 pixels, sans débordement horizontal après mise en page.
- Sauvegarde volontairement refusée par un serveur de test : état non enregistré conservé, reprise réussie, session et annotations retrouvées après rechargement.
- Export ONNX réel réussi. Le modèle NCNN exporté a aussi été chargé et exécuté par le script fourni, sur le Mac.
- Raspberry `<local-host-redacted>` préconfiguré dans le dossier local livré. Les ports caméra et compagnon n’étaient pas joignables depuis cette session ; le raccordement au matériel reste à effectuer.
- Modes clair et sombre vérifiés dans le navigateur : choix conservé après rechargement, réglages saisis préservés pendant le changement de thème, fenêtres et formulaires sombres, bouton accessible sur mobile à 390 pixels sans débordement horizontal.
