# Envoi automatique des clips Medal

Chaque fois que tu enregistres un clip avec la touche Medal, ce programme le coupe au bon passage,
le compresse et le fait poster par le bot dans le salon des clips (module 🎬 Clips, onglet Général du site).

## Le passage choisi

Un clip Medal, ce sont les dernières secondes **avant** l'appui sur la touche : l'action est donc à la fin.

- Par défaut, le programme garde les `seconds` dernières secondes (20 s).
- Il écoute aussi le son : si le moment le plus fort du clip (tirs, kill, cris) arrive trop tôt pour
  entrer dans ces 20 s, il recule le passage pour le garder, avec 5 s après lui.
- Les découpes que tu fais toi-même dans l'éditeur de Medal (`D:\Edits`, `…-trim-…`) ne sont pas postées.
- Les clips déjà présents au premier lancement non plus : seulement les nouveaux.

## Installation (une fois)

1. **Sur Railway**, service du site : ajoute la variable
   `CLIP_UPLOAD_KEYS = <clé>:<ID du serveur>:<ton ID Discord>`.
   - `<clé>` : au moins 24 caractères au hasard (c'est un mot de passe : ne la partage pas).
   - Les IDs : mode développeur de Discord, puis clic droit sur le serveur ou sur toi, « Copier l'identifiant ».
   - Le clip est posté à ton nom, sur ce serveur : la clé ne permet rien d'autre.
2. **Sur le site**, onglet Général : module 🎬 Clips coché, salon des clips choisi.
3. **Sur ton PC**, dans ce dossier :
   ```
   pip install -r requirements.txt
   ```
   puis copie `config.example.json` en `config.json` et remplis `site_url` (l'adresse du site) et `key`.

## Lancer

- Pour essayer : `python medal_watcher.py` (le journal s'affiche, Ctrl+C pour arrêter).
- Tester le passage choisi sur un clip, sans rien poster : `python medal_watcher.py --test "D:\Clips\Jeu\clip.mp4"`.
- Sans fenêtre : double-clic sur `lancer.bat` (journal dans `watcher.log`).
- Au démarrage de Windows : `Win + R`, tape `shell:startup`, et mets-y un raccourci vers `lancer.bat`.

## Réglages (`config.json`)

| Clé | Par défaut | Rôle |
|---|---|---|
| `seconds` | 20 | durée du passage posté |
| `max_mb` | 10 | taille max du fichier (10 Mo passe partout ; 50 si le serveur est boosté niveau 2) |
| `clips_folder` | celui de Medal | dossier `Clips` de Medal, si la détection automatique se trompe |
| `poll_seconds` | 3 | fréquence de vérification du dossier |

## Si un clip n'arrive pas

Regarde `watcher.log` : « Refusé » donne la raison (clé fausse, module coupé, pas de salon), et
« Site injoignable » est réessayé tout seul (10 s, 1 min, 5 min).
