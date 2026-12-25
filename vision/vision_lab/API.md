# Contrat interne Vision Lab

Application locale, un projet persistant. Serveur Python standard library, boucle locale port 8765. Toutes les réponses sont JSON sauf les fichiers et les archives. Erreur HTTP: `{error: "message français"}`. Entrées non fiables validées. Aucun succès simulé.

## Etat
`GET /api/state` -> `{project:{name, classes:[{id:number,name,color}], pi_url:string}, images:[{id,name,width,height,boxes:[{class_id:number,x,y,w,h}],reviewed:boolean,split:"train"|"val"|"test",group:string,url:string}], jobs:[job], capabilities:{yolo:boolean,device:string}, model:{available:boolean,job_id?:string}, exports:[{id,format,name,url}], stats:{...}}`.

`GET /api/health` -> `{ok:true,...}`. `GET /api/events` n'est pas requis: polling de l'état toutes les 2 secondes sur entraînement.

## Projet / images
- `POST /api/project` `{name?,pi_url?}` -> project. Pi_url vide déconnecte; HTTP LAN et boucle locale seulement, validation backend.
- `POST /api/classes` `{name}` -> class. Ids stables et monotones. `DELETE /api/classes/{id}` refuse si classe utilisée par des boîtes; nom couleur sûrs. `PATCH /api/classes/{id}` `{name}` facultatif.
- `POST /api/images` `{name,data_url,group?,split?}` -> image. PNG/JPEG/WebP. Dimensions vérifiées par Pillow si dispo, sinon parse PNG/JPEG. Maximum 15 Mo/image. Split défaut train; group défaut import batch id fourni par frontend.
- `GET /api/images/{id}/file` -> image.
- `PUT /api/images/{id}` `{boxes?,reviewed?,split?,group?}` -> image. Boîtes normalisées coin gauche. Reviewed vrai possible sans boîte: image négative. Modification boîtes remet reviewed faux sauf si explicitement fourni.
- `DELETE /api/images/{id}` -> `{ok:true}`.
- `POST /api/split` `{validation:20,test:10}` -> `{...}`. Division déterministe par groupes; ne pas mélanger vues d'une même session entre train/val/test. Refuse si <3 groupes non vides. Groupes images non review ignorées. Sessions import/capture donnent un groupe; frontend permet changement par image. Session de validation peut être assignée manuellement.
- `GET /api/dataset/check` -> `{ready:boolean,errors:[string],warnings:[string],counts:{total,reviewed,train,val,test},classes:[{id,name,train,val,test}],version:string}`. Ready si >=1 classe, >=2 images train review, >=1 val review, >=1 boîte train/classe, groupes cohérents (aucun groupe dans plusieurs splits). Test facultatif warning; imbalance/rareté warnings, jamais seuil magique 100 images. Une image non review n'est jamais incluse.
- `GET /api/dataset/download` -> vrai zip YOLO avec images et labels, data.yaml (ordre ids stables remappé aux ids YOLO contigus), README + manifest (session/groups). Toutes images review uniquement. Vérifie train/val. Ne bloque pas faible quantité.
- `GET /api/backup` -> ZIP projet entier pour restauration.
- `POST /api/restore` `{data_url}` -> état; backup validé, replace atomique, action confirmé frontend. Si trop complexe écrire endpoint puis documenter limite, ne pas mettre faux bouton.

## Raspberry
- `GET /api/pi/status` -> résultat health companion.
- `GET /api/pi/frame` -> JPEG proxied /frame.jpg companion; backend ne garde pas URL arbitraire via query. Timeout 5s.
- `POST /api/pi/capture` `{group,split?}` -> image depuis /frame.jpg.
- `POST /api/pi/deploy` `{export_id}` -> réponse du Pi /model upload (zip, limite, atomic). Réussite seulement sur confirmation HTTP du Pi. Après transfert aucune promesse auto robot actif.

## Vrai YOLO (optional import lazy)
- `POST /api/train` `{model:"yolo26n.pt"|"yolo11n.pt",epochs:30,imgsz:640,batch:4,device:"auto"|"cpu"|"mps"}` -> job (202). Refuse dépendance absente, dataset invalide, job actif. Snapshot immuable du dataset (classes/groupes/remap manifest/version). Process enfant stoppable, isolation poids originaux.
- `POST /api/jobs/{id}/stop` -> job; stop real process; ne jamais annoncer done.
- `GET /api/jobs/{id}` -> job; `GET /api/state` jobs triés récent d'abord max 10.
- job `{id,type:"train"|"export",status:"queued"|"running"|"done"|"failed"|"stopped",created_at,epoch,epochs,metrics:[{epoch,box_loss,map50,map5095,precision,recall}],log:[string],error?,config?,model_url?}`. Vrai CSV Ultralytics, reprendre jobs interrompus en stopped après restart. Model available si best.pt existe et statut done; associer class remap du snapshot.
- `POST /api/predict` `{image_id?,data_url?,conf:0.35}` -> `{boxes:[{class_id,x,y,w,h,confidence,name}],elapsed_ms,model_version,metrics?}`. Réel best.pt seulement, no fake. Map names/classes du modèle entraîné snapshot même si projet modifié. Serial lock predict, processtype recommandé.
- `POST /api/export` `{format:"pivision8"|"ncnn"|"onnx",imgsz:640}` -> job. NCNN default recommandé Pi, conversion real. Pas quantization fictive. Prérequis réel. Exports liste téléchargement zip/fichier via `/api/exports/{id}/file`. NCNN zip contient modèles et labels snapshot et README + script d'inférence Pi. Peut inclure best.pt à part via model_url.

Serveur `python3 server.py --port 8765 --data-dir PATH`; static/ servi. Modules `worker.py` si besoin. Start.command Mac crée .venv si absent et lance serveur (aucune installation réseau silencieuse); Install-YOLO.command explicite installe requirements.txt. requirements optionnel Ultralytics et Pillow. `.gitignore`: data, .venv, __pycache__. Ne pas écrire test sur frontend implementation miroir.


## PiVision 8

Avec `{"format":"pivision8"}`, le dernier entraînement réussi doit être YOLO26 nano. Les dimensions sont fixes. Télécharger le ZIP via la liste des exports. Seul le format `ncnn` standard utilise `/api/pi/deploy`. Le lanceur PiVision attend `pivision.json` et les répertoires `256/`, `288/`, `320/`, chacun contenant `model.ncnn.bin`, `model.ncnn.param` et `metadata.yaml`.
