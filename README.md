# Bot Discord personnalisable

Un bot Discord modulaire (XP, musique, modération, jeux, Twitch, webtoons…) utilisable sur
n'importe quel serveur, et son site d'administration.

```
Discord/
├── bot/      ← le bot (Python, discord.py)          → bot/ARCHITECTURE.md
├── web/      ← le site d'administration             → web/README.md
│   ├── app/  ←   interface (Angular)
│   └── api/  ←   API (Node + TypeScript)
└── shared/   ← modules.json : modules et permissions, lus par le bot ET le site
```

Le bot et le site partagent la même base PostgreSQL. Quand le site modifie la configuration
d'un serveur, il prévient le bot (PostgreSQL `NOTIFY`), qui l'applique sans redémarrer.

## Lancer le bot

```bash
python3.12 -m venv .venv312               # une seule fois
source .venv312/bin/activate
pip install -r bot/requirements.txt       # une seule fois
cp bot/.env.example bot/.env              # une seule fois, puis remplis-le
python bot/main.py
```

Au démarrage, la console affiche le lien d'invitation (permissions minimales).
Sur chaque serveur, un admin configure le bot avec `/setup` ou depuis le site.

## Lancer le site

Voir [web/README.md](web/README.md) : configuration OAuth2 Discord, puis

```bash
cd web/api && npm install && npm run dev  # API  → http://localhost:3000
cd web/app && npm install && npm start    # site → http://localhost:4200
```

## Tests

```bash
source .venv312/bin/activate && pip install -r bot/requirements-dev.txt
cd bot && python -m pytest -q tests      # bot
cd web/api && npm test                   # API
```

Les tests qui utilisent PostgreSQL ne tournent que si `TEST_DATABASE_URL` est défini. Mets-y une base
**jetable** (ils vident les tables), par exemple `docker run -e POSTGRES_PASSWORD=test -p 5433:5432 postgres:17`
puis `TEST_DATABASE_URL=postgresql://postgres:test@localhost:5433/postgres` — jamais la base du bot.
Lance d'abord les tests du bot (ils créent le schéma), puis ceux de l'API.

GitHub Actions (`.github/workflows/ci.yml`) lance tout ça à chaque push / pull request, plus le build du site.

## Déployer sur Railway

Deux services dans le même projet que la base PostgreSQL, tous deux construits **depuis la racine du repo** :

| Service | Dockerfile | Variables |
|---|---|---|
| Bot | `bot/Dockerfile` | `DISCORD_TOKEN`, `DATABASE_URL`, `TWITCH_CLIENT_ID`, `TWITCH_CLIENT_SECRET`, `BOT_API_TOKEN` ; optionnels `YOUTUBE_COOKIES` (voir ci-dessous), `BACKUP_CHANNEL_ID`, `SITE_URL` (adresse du site : bouton « Voir ma page » sous `/profile`) |
| Site | `web/Dockerfile` | les mêmes `DISCORD_TOKEN`, `DATABASE_URL` + `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `SESSION_SECRET`, `PUBLIC_URL`, `DISCORD_REDIRECT_URI` (`https://<domaine>/api/auth/callback`), `NODE_ENV=production`, `BOT_API_URL`, `BOT_API_TOKEN` ; optionnelle `CLIP_UPLOAD_KEYS` (envoi automatique des clips Medal : voir `tools/medal-watcher/README.md`) |

Dans Railway : *Settings → Build → Dockerfile Path*. Pour le site, génère un domaine public et ajoute
son URL de redirection dans le Developer Portal. Un seul bot doit tourner à la fois avec le même token
(arrête la version locale).

### Le site parle au bot (statut, aperçus, playlists)

Le bot ouvre une petite API HTTP (port 8080) que seul le site utilise, par le **réseau privé** de Railway
(pas de domaine public à créer pour le bot) :

1. Génère un secret : `openssl rand -hex 32`.
2. Service **bot** : `BOT_API_TOKEN=<le secret>`.
3. Service **site** : `BOT_API_TOKEN=<le même secret>` et `BOT_API_URL=http://${{bot.RAILWAY_PRIVATE_DOMAIN}}:8080`
   (remplace `bot` par le nom exact du service du bot dans Railway).

Sans ces variables, tout le reste marche ; la page `/status` affiche « Hors ligne » et les aperçus de cartes
ne s'affichent pas.

### Alertes et sauvegardes

- **Alertes** : le propriétaire de l'application Discord reçoit un message privé si le bot s'est arrêté
  brutalement, redémarre en boucle (3 démarrages en 10 minutes) ou rencontre une erreur dans une commande
  (une fois par 10 minutes pour la même erreur). Un redéploiement Railway n'est pas une alerte.
- **Sauvegarde** : chaque nuit à 3 h (heure de Paris), toutes les tables partent en CSV dans un zip, en
  message privé au propriétaire ou dans le salon `BACKUP_CHANNEL_ID` (10 Mo max sur Discord). Pour restaurer :
  `python bot/tools/restore_backup.py sauvegarde-AAAA-MM-JJ.zip "<DATABASE_URL>" --yes` (vide puis remplit les
  tables de la sauvegarde). Les backups de Railway (onglet *Backups* de la base) restent un bon complément.

### Musique : YouTube bloque le serveur

Depuis un hébergeur, YouTube répond souvent « Sign in to confirm you're not a bot ». Le bot se rabat
alors sur SoundCloud. Pour garder YouTube, donne-lui des cookies d'un compte YouTube **secondaire**
(le compte peut être restreint) :

1. Ouvre une fenêtre de navigation privée, connecte-toi à YouTube, puis va sur `youtube.com/robots.txt`.
2. Exporte les cookies au format `cookies.txt` (extension « Get cookies.txt LOCALLY »), puis ferme la fenêtre privée.
3. `base64 -i cookies.txt | pbcopy` et colle le résultat dans la variable `YOUTUBE_COOKIES` du service bot.
4. Supprime `cookies.txt` de ton ordinateur. À refaire quand YouTube bloque de nouveau (cookies expirés).

Au démarrage, les logs du bot disent si les cookies sont lus (« 🍪 Cookies YouTube chargés… compte connecté »).
yt-dlp a aussi besoin de **Deno** (installé par `bot/Dockerfile`) : sans lui, YouTube bloque même avec des cookies.
Le bot lance aussi un serveur de **PO token** (plugin `bgutil-ytdlp-pot-provider`, dans la même image) :
une preuve « vrai navigateur » que YouTube demande de plus en plus. Les logs disent « 🔑 Serveur PO token
YouTube prêt. ». Il complète les cookies, il ne les remplace pas.
Le blind test, lui, n'utilise pas SoundCloud : la version SoundCloud serait souvent un autre morceau.

## Ajouter un module

Ajoute-le dans [shared/modules.json](shared/modules.json) (cogs, permissions nécessaires, salon) :
il apparaît dans le `/setup` du bot et sur le site. Le détail est dans
[bot/ARCHITECTURE.md](bot/ARCHITECTURE.md).
