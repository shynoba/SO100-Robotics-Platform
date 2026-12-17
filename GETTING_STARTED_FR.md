# Installation locale et publication GitHub

## Depuis le Finder (recommandé)

1. Décompresser `SO100-Robotics-Platform.zip` dans Documents sur ton Mac. Le dossier contient déjà un dépôt Git local (`.git`, dossier caché) et un historique de deux commits.
2. Ouvrir GitHub Desktop (https://desktop.github.com/), se connecter à son compte GitHub.
3. Choisir File → Add Local Repository, puis sélectionner le dossier `SO100-Robotics-Platform` extrait (pas le ZIP).
4. Cliquer sur Publish repository. Nom conseillé : `SO100-Robotics-Platform`. Garder **Keep this code private** coché jusqu'à la revue de diffusion. Aucun serveur n'a été configuré par l'archive.
5. Après chaque travail, enregistrer les fichiers dans ce même dossier. GitHub Desktop affiche les modifications : sélectionner les fichiers, écrire un message, Commit to main, puis Push origin.

## Depuis le Terminal

```bash
cd ~/Documents/SO100-Robotics-Platform
git status
git log --oneline --decorate -5
```

Si nécessaire, configurer uniquement ce dépôt avec les informations choisies :

```bash
git config user.name "Benjamin Piras"
git config user.email "TON_ADRESSE_GITHUB_OU_NOREPLY"
```

Sur GitHub, créer un dépôt **privé vide**, sans README ni licence précréés. Puis remplacer `TON_COMPTE` :

```bash
git remote add origin https://github.com/TON_COMPTE/SO100-Robotics-Platform.git
git push -u origin main
git push origin v0.1.0
```

Pour enregistrer une modification documentaire :

```bash
git status
git add ROADMAP.md docs/mon_document.tex
git commit -m "docs: update engineering specification"
git push
```

Adapter les chemins aux fichiers réellement modifiés. Ne pas utiliser `git add .` sans avoir relu les changements. Les deux commits initiaux sont des imports réellement créés avec l'archive, attribués à un compte technique local, sans simuler l'historique de travail de Benjamin.

## Contrôles

```bash
python3 scripts/check_repository.py
python3 -m unittest discover -s tests -v
```

## Quand le robot avance

1. Mettre à jour le livrable correspondant (source et PDF si pertinent).
2. Mettre à jour `ROADMAP.md`, et les registres de validation si concernés.
3. Enregistrer les résultats et leur provenance dans `experiments/`.
4. Faire un commit portant sur une seule modification cohérente.
5. Pour une étape stable, créer un tag seulement après revue ; ne pas réutiliser un tag déjà publié.

Utiliser GitHub Issues pour les tâches et anomalies. Les modèles sont prêts dans `.github/ISSUE_TEMPLATE/`. Il est possible de continuer à travailler localement avant la publication.
