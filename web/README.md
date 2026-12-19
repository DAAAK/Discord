# Site d'administration du bot

Angular (`app/`) + API Node/TypeScript (`api/`). Connexion avec Discord :

- chaque admin gère **ses** serveurs (ceux où il a « Gérer le serveur »), par onglets :
  - **Général** : modules, salons, permissions du bot, retirer le bot ;
  - **XP** : XP par message, délai, salons/catégories ignorés, message de passage de niveau,
    récompenses de niveau (rôles), classement avec modification de l'XP d'un membre ;
  - **Bienvenue** : messages d'arrivée / de départ (variables `{user}`, `{server}`…), carte image ;
  - **Rôles** : publier un panneau de rôles en libre-service (boutons) ;
  - **Commandes** : toutes les commandes du bot par module (lues dans le code, rien à saisir) ;
  - **Gacha** : délai entre deux tirages, tableau des raretés (chances, XP), meilleurs collectionneurs ;
  - **Contenu** : GIFs, webtoons, streamers Twitch ;
  - **Historique** : qui a changé quoi, depuis le site ou depuis Discord ;
- le **propriétaire du bot** (celui du Developer Portal, ou listé dans `OWNER_IDS`) voit en plus tous
  les serveurs du bot et un **tableau de bord** (serveurs, membres, commandes les plus utilisées,
  derniers changements) ;
- on peut **retirer le bot** d'un serveur, ou l'**ajouter** sur un serveur où il n'est pas.

Le site écrit dans la même base que le bot (table `GuildSettings`) et le prévient par
PostgreSQL `NOTIFY` : le bot applique les changements tout de suite, sans redémarrer.
Les modules et permissions viennent de `../shared/modules.json`, comme pour le bot.

> Le site ne peut pas *donner* une permission au bot : sur Discord, seul un admin du serveur
> peut le faire. Le bouton « Accorder les permissions » ouvre la page Discord qui le propose,
> avec uniquement les permissions utiles aux modules activés.

## 1. Configurer l'application Discord (une fois)

Dans le [Developer Portal](https://discord.com/developers/applications) → ton application → **OAuth2** :

1. copie le **Client ID** et le **Client Secret** ;
2. dans **Redirects**, ajoute `http://localhost:4200/api/auth/callback`.

## 2. Configurer l'API

```bash
cd web/api
cp .env.example .env
```

Remplis `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET` et `SESSION_SECRET` (`openssl rand -hex 32`).
`DISCORD_TOKEN` et `DATABASE_URL` sont lus dans le `.env` du bot (`bot/.env`).

Le bot doit avoir démarré au moins une fois avec la nouvelle version (il crée la table `GuildSettings`).

## 3. Lancer en développement

Deux terminaux :

```bash
cd web/api && npm install && npm run dev     # API sur http://localhost:3000
cd web/app && npm install && npm start       # site sur http://localhost:4200
```

Ouvre http://localhost:4200. Angular redirige `/api` vers l'API (`app/proxy.conf.json`).

## 4. Production

```bash
cd web/app && npx ng build          # → app/dist/app/browser
cd web/api && npm run build && NODE_ENV=production npm start
```

L'API sert alors aussi le site : une seule adresse. Une image Docker prête à l'emploi est décrite
dans `web/Dockerfile` (voir « Déployer sur Railway » dans le README racine). Mets `PUBLIC_URL` et `DISCORD_REDIRECT_URI`
sur ton vrai domaine (en HTTPS : les cookies de session sont `secure` en production) et ajoute
la nouvelle URL de redirection dans le Developer Portal.

## Tests

```bash
cd web/api && npm test     # validations + catalogue
```

Le test de bout en bout de l'API (Discord simulé) tourne si `TEST_DATABASE_URL` pointe vers une base
**jetable** dont le schéma a été créé par les tests du bot (voir le README racine). Il refuse de
tourner sur la base de `bot/.env`.

## Organisation

| Dossier | Rôle |
|---|---|
| `api/src/app.ts` / `server.ts` | Application Express (routes, erreurs, site compilé) / démarrage |
| `api/src/routes/` | `auth` (connexion Discord), `guilds` (liste), `commands` (commandes du bot), `owner` (tableau de bord), `status` (page de statut publique) |
| `api/src/bot-api.ts` | Appels à l'API interne du bot (`BOT_API_URL` + `BOT_API_TOKEN`) : statut, aperçus des cartes, recherche et import de musiques |
| `api/src/routes/guild/` | Un serveur : `details`, `settings`, `options` (réglages XP/bienvenue), `xp` (classement, rôles de niveau), `content` (GIFs, webtoons, streamers), `panels` (panneaux de rôles), `playlists` (playlists et recherche de musiques), `previews` (aperçus des cartes), `gacha` (raretés de `shared/gacha.json` + meilleurs collectionneurs), `audit` |
| `api/src/options-schema.ts` / `content-kinds.ts` | Validation des réglages et du contenu |
| `api/src/access.ts` | Qui peut gérer quel serveur (admin du serveur ou propriétaire du bot) |
| `api/src/discord/` | Appels à l'API Discord (token du bot / de l'utilisateur), calcul des permissions |
| `api/src/db/` | Accès PostgreSQL ; chaque écriture fait un `NOTIFY` vers le bot et une ligne dans `AuditLog` |
| `app/src/app/pages/` | `login`, `servers` (liste), `server/` (un onglet par dossier, dont `music` pour les playlists), `dashboard` (propriétaire), `status` (statut du bot, public) |
| `app/src/app/core/i18n.ts` / `i18n.en.ts` | Langue du site (FR / EN, bouton en haut à droite, gardée par navigateur) : `{{ 'Texte' \| t }}` traduit un texte français grâce au dictionnaire anglais. `npm run check:i18n` liste les textes sans traduction (lancé en CI). |
| `app/src/app/shared/` | `card-preview` (aperçu d'une carte avec ta vraie photo), `audit-list` |
| `app/src/app/core/` | Client de l'API, `GuildStore` (serveur affiché), garde de connexion, types |
