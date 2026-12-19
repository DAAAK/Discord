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
| Bot | `bot/Dockerfile` | `DISCORD_TOKEN`, `DATABASE_URL`, `TWITCH_CLIENT_ID`, `TWITCH_CLIENT_SECRET`, optionnel `YOUTUBE_COOKIES` (voir ci-dessous) |
| Site | `web/Dockerfile` | les mêmes `DISCORD_TOKEN`, `DATABASE_URL` + `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `SESSION_SECRET`, `PUBLIC_URL`, `DISCORD_REDIRECT_URI` (`https://<domaine>/api/auth/callback`), `NODE_ENV=production` |

Dans Railway : *Settings → Build → Dockerfile Path*. Pour le site, génère un domaine public et ajoute
son URL de redirection dans le Developer Portal. Un seul bot doit tourner à la fois avec le même token
(arrête la version locale).

### Musique : YouTube bloque le serveur

Depuis un hébergeur, YouTube répond souvent « Sign in to confirm you're not a bot ». Le bot se rabat
alors sur SoundCloud. Pour garder YouTube, donne-lui des cookies d'un compte YouTube **secondaire**
(le compte peut être restreint) :

1. Ouvre une fenêtre de navigation privée, connecte-toi à YouTube, puis va sur `youtube.com/robots.txt`.
2. Exporte les cookies au format `cookies.txt` (extension « Get cookies.txt LOCALLY »), puis ferme la fenêtre privée.
3. `base64 -i cookies.txt | pbcopy` et colle le résultat dans la variable `YOUTUBE_COOKIES` du service bot.
4. Supprime `cookies.txt` de ton ordinateur. À refaire quand YouTube bloque de nouveau (cookies expirés).

## Ajouter un module

Ajoute-le dans [shared/modules.json](shared/modules.json) (cogs, permissions nécessaires, salon) :
il apparaît dans le `/setup` du bot et sur le site. Le détail est dans
[bot/ARCHITECTURE.md](bot/ARCHITECTURE.md).
