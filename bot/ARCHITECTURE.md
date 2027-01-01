# Project architecture

A guide to how the bot is organised and what every file does.

**Rule of the project: no `.py` file is longer than 100 lines.** When something grows,
split it into a new file inside the right folder instead of making a file longer.

---

## 1. The big picture

```
Discord/
├── bot/                ← this document: the Python bot
│   ├── main.py         ← entry point (from the repo root: `python bot/main.py`)
│   ├── config.py       ← reads bot/.env (token, DB, Twitch keys, FFmpeg) – no channel IDs
│   ├── core/           ← the bot itself: start-up, intents, extension loading
│   ├── cogs/           ← features (one folder per feature = slash commands)
│   ├── database/       ← everything that talks to PostgreSQL
│   ├── services/       ← helpers that are not Discord commands (images, Twitch API, XP)
│   ├── events/         ← global Discord events (messages)
│   ├── utils/          ← small shared tools (permission / channel checks)
│   └── assets/         ← images used by the bot (rank card background, ...)
├── shared/             ← modules.json: modules + permissions, read by the bot AND the website
└── web/                ← admin website: Angular (web/app) + Node API (web/api) – see web/README.md
```

Paths in the rest of this document are relative to `bot/`.

### What happens when you start the bot

1. `main.py` (run `python bot/main.py`) creates a `DiscordBot` (from `core/bot.py`) and runs it with the token.
2. `DiscordBot.__init__` creates the `Database`, `XPService`, `TwitchService` and `MessageEvents`.
3. `setup_hook` (still in `core/bot.py`):
   1. connects to PostgreSQL and tests the connection,
   2. creates the `GuildSettings` table and migrates the old tables to multi-server (`database/migrations.py`),
   3. loads every cog listed in `core/extensions.py`,
   4. syncs the slash commands globally (every server the bot is in).
4. `on_ready` adds the members of every server to the XP table (`core/members.py`).
5. Every message goes to `events/messages.py` → `services/xp/` (XP gain, if the XP module is on) and then to commands. Games give XP through `services/xp/games.py` `reward_game_xp`: amounts set on the website's XP tab (`hangmanXp`, `rpsXp`, `quizXpEasy/Normal/Hard`, `emojiXp`, `anagramXp`, `blindtestXp`), at most `gameXpDailyCap` per member per day. Gacha XP per rarity is set on the Gacha tab (`xpCommon`… `xpMythic`, default from `shared/gacha.json`).

### Multi-server: everything is configured with `/setup`

The bot works on any server. Nothing server-specific lives in `.env` anymore:

- **Modules and channels** are chosen by an admin with `/setup` and stored in `GuildSettings`
  (`modules`, `channels`). A server that never ran `/setup` has every module on and no channel restriction.
- **Data is per server**: `UserXP`, `Gifs`, `Webtoons`, `Streamers`, `Commands` (and `Playlists`) all have a
  `GuildId` column. The same user has a different XP on each server.
- **Permanent messages** (help menu, webtoon list) are created by the bot in the chosen channel;
  their IDs are stored in `GuildSettings.messages` (`utils/permanent_message.py`).
- **Admin commands** require Discord permissions (`@requires_permissions(manage_guild=True)`,
  `ban_members` for `/ban`, ...) instead of role IDs.
- **Disabled module** → its commands answer "module non activé" (`core/tree.py`).
- **The website** (`web/`) edits the same `GuildSettings` rows and sends a PostgreSQL `NOTIFY guild_settings_changed`;
  the bot listens (`GuildSettingsService.listen`), clears its cache and fires `on_guild_configured` – no restart needed.

---

## 2. The two patterns used everywhere

### a) A cog = a folder made of small "mixin" files

Before, a cog was one big file with one big class. Now each cog is a **folder**:

```
cogs/gifs/
├── __init__.py      ← contains setup(bot): this is what load_extension("cogs.gifs") calls
├── cog.py           ← the final GifsCog class, built from the pieces below
├── autocomplete.py  ← one piece (mixin)
└── slash/
    ├── send.py      ← /gif          (one piece)
    ├── add.py       ← /add-gif      (one piece)
    └── edit.py      ← /update-gif, /delete-gif
```

Each piece is a small class (a *mixin*) holding one or a few commands. `cog.py` glues them together:

```python
class GifsCog(EditGifMixin, AddGifMixin, SendGifMixin, GifAutocompleteMixin, commands.Cog):
```

discord.py automatically finds the commands in every piece, so it behaves exactly like one big class.
Inside any piece, `self` is the full cog (so `self.bot`, `self.database`, ... work everywhere).

> **Order matters:** commands are registered from the **last** mixin to the first.
> That's why the lists in `cog.py` look "reversed" – it keeps the original command order.

### b) The database = one class made of small "repository" files

`database/database.py` builds the `Database` class from one repository per topic
(webtoons, gifs, xp, streamers, playlists, ...). All of them share one connection pool
(`database/connection.py`). In the code you still just do:

```python
await self.bot.database.add_gif(name, url)
```

and import it with `from database import Database`.

---

## 3. Every file explained

### Root

| File | What it does |
|---|---|
| `main.py` | Entry point. Creates the bot and runs it with `DISCORD_TOKEN`. |
| `config.py` | Loads `.env`: token, DB URL, Twitch keys, FFmpeg path, `BOT_API_TOKEN` / `BOT_API_PORT` (internal API), `BACKUP_CHANNEL_ID`, and the optional `GUILD_ID` (only used to attach pre-multi-server data to your original server). Crashes early with a clear message if one is missing. |
| `requirements.txt` / `requirements-dev.txt` | Python dependencies / + pytest. |
| `Dockerfile` | Image of the bot (Python + ffmpeg), built from the repo root. |
| `tests/` | pytest: XP formula, templates, catalog (permission bits, cogs), settings cache, level rewards, the 100-line rule, and the repositories on a throw-away database (`TEST_DATABASE_URL`). |
| `.env` / `.env.example` | Your secrets / a template of the variables needed (in `bot/`; the website's API reads it too). |
| `locales/` | Bot texts in French and English (`fr.json`, `en.json`, flat keys like `card.level`). Slash command names, descriptions, options and English menu choices are all in `shared/commands.json`. |
| `tools/restore_backup.py` | Restores a nightly backup zip into a database (`--yes` required: the tables are emptied first). |
| `assets/crapule/` | The robot mascot: `cartes/` (welcome / goodbye cards), `robot_fond_transparent/` (poses used on the images). |

### `core/` – the bot itself

| File | What it does |
|---|---|
| `__init__.py` | Exposes `DiscordBot`. |
| `bot.py` | The `DiscordBot` class: creates the services, start-up sequence (`setup_hook`, then `LISTEN` for changes made on the website), `on_ready`, `on_message`, `on_member_join`, command usage stats (`on_app_command_completion`), clean shutdown. |
| `intents.py` | Which Discord events the bot is allowed to receive (members, messages, voice, presences). |
| `extensions.py` | **The list of cogs to load** (add new cogs here) + global slash command sync (commands deleted from the code disappear from Discord). |
| `guild_commands.py` | Slash commands published server by server in the server's language (chosen on the website): the code's commands are templates, copied and renamed from `shared/commands.json` (names, options, menu choices, groups such as `/coins add`). Published after start-up, when the bot joins a server and when the language changes on the website; no global commands. |
| `lifecycle.py` | Everything running next to the commands: starts the live status, the nightly backup, the internal API, the event-loop monitor, the stale-command cleanup; clean stop on `SIGTERM` (Railway redeploy); start-up alert to the owner; `AlertOnErrorMixin` (event errors → owner DM). |
| `presence.py` | Live status every 30 s: « Écoute <title> » when music plays, « Dort 💤 » from 1 h to 8 h (Paris), otherwise « Surveille N cowboys » and friends, rotating every 2 min. |
| `backup_task.py` | Every night at 3 h (Paris): all tables as CSV in a zip, sent to `BACKUP_CHANNEL_ID` or to the owner in DM. |
| `loop_monitor.py` | Warns in the logs when the bot is blocked for more than 1.5 s (commands would expire). |
| `tree.py` | `ModuleCommandTree`: blocks commands of modules disabled in `/setup` + fallback error messages (in the server's language); a real crash in a command alerts the owner. |
| `members.py` | Adds the members of every server (one query per server) and every new member to the XP table. |

### `database/` – PostgreSQL

| File | What it does |
|---|---|
| `__init__.py` | Exposes `Database` (`from database import Database`). |
| `database.py` | Builds `Database` from all repositories below. **Add new repositories here.** |
| `connection.py` | Connection pool: `connect`, `disconnect`, `test_connection`, `_get_pool`. Every repository inherits it. |
| `schema.py` | Creates every table if missing (a brand new database works out of the box): settings, XP, gifs, webtoons, streamers, help, playlists, `LevelRoles`, `Warnings`, `AuditLog`, `CommandStats`, `BotRuns`, gacha. `schema_extra.py`: `ServerActivity` (hourly counters for the site's Statistics tab), `QuizWins`, and the economy: `Wallets` (balance, `/daily` streak, today's game earnings), `ShopItems` (created on the website; `Kind`: xp_boost, xp_pack, gacha, streak_shield, color, crime, mystery_box, gacha_pack, coin_boost, daily_double, badge, golden_poster, wheel_spin, double_win; the old `role` and `custom` items are deleted at startup), `ShopPurchases` (temporary roles sold before roles left the shop, still removed when their time is up), `XPBoosts`, `CoinBoosts`, `MemberBadges`, `MemberPerks` (personal colour role, custom WANTED crime, golden poster); `Wallets.Shields` (streak shields), `Wallets.DoubleDailies`, `Wallets.LastSpin` and `Spins` (`/roue`), `Wallets.DoubleWins` (« Double ou rien »), `Wallets.GachaTickets` (free `/gacha` rolls won on the wheel or in a chest); `RewardLog` (what each member received: shop, gift, wheel, chest; the last 30 kept, for `/inventory`); `GameXp` (XP earned in games today, for the daily cap). |
| `migrations.py` | One-time migration: adds `GuildId` to the old tables, fills it with `GUILD_ID`, turns `UNIQUE(Name)` into `UNIQUE(GuildId, Name)`. Does nothing once done. |
| `repositories/guild_settings.py` | `GuildSettings` table: modules, channels and permanent messages of each server. |
| `repositories/options.py` | Module settings edited on the website (`GuildSettings.Options`, JSON). |
| `repositories/level_roles.py` | `LevelRoles`: role given at a level. |
| `repositories/warnings.py` | `Warnings`: `/warn` history. |
| `repositories/gacha.py` | `GachaRolls` (start of the period and rolls used, claimed atomically: no extra roll) and `GachaCards` (collection). Exclusive: a unique index on (`GuildId`, `CharacterId`), so `claim_gacha_card` gives a character to one member only (the first click wins). |
| `repositories/gacha_claims.py` | `gacha_owner`, `taken_gacha_ranks` (to draw a free character), `take_gacha_claim` / `release_gacha_claim` (time between two claims, `GachaClaims`), `reset_gacha_timers` (empties `GachaRolls` and `GachaClaims` for one member or the whole server). |
| `repositories/gacha_fusion.py` | `gacha_fusion_cards` (a member's cards of a rarity, least popular first) and `fuse_gacha_cards` (all or nothing). |
| `repositories/gacha_animes.py` | `GachaAnimes` (cover and trio of each anime, AniList cache, read by the website too) and `GachaTrios` (trio bonuses already paid): `gacha_anime_counts`, `gacha_anime_cards` (every card of an anime on the server, with its owner), `missing_gacha_animes`, `record_gacha_trio` (true only the first time). Tables in `schema_gacha_animes.py`. |
| `repositories/gacha_tiers.py` | Anime collection tiers (mixed into `GachaAnimesRepository`): `gacha_anime_count`, `gacha_anime_collectors` (biggest collectors of an anime, ties: first arrived), `gacha_anime_leaders` (the #1 of every anime from a minimum), `gacha_tiers_reached` / `record_gacha_tier` (`GachaAnimeTiers`: a tier reward is paid once per member, anime and tier; cleared by `reset_gacha`), `free_anime_characters` (free characters of some animes between two ranks, from `GachaRanking`), `gacha_server_animes`. |
| `repositories/gacha_market.py` | `GachaMarket` (one sale per character, table in `schema_gacha_market.py`): `sell_gacha_card`, `cancel_gacha_sale`, `gacha_market` (drops stale sales first), `buy_gacha_card` (status ok / gone / price / own / poor), `gacha_value_ranking`, `gacha_trio_ranking`. |
| `repositories/draft.py` | `DraftCharacters` (table in `schema_draft.py`): `draft_characters` (one server's changes to the draft characters), `save_draft_character`. The website writes the same table (Draft tab). |
| `repositories/timers.py` | `member_timers`: in one query, a member's /gacha rolls used in the current period and when they all come back, next claim, next /daily and free /roue spin (None = available), free /gacha rolls and bought spins. Reads only, never reserves. |
| `repositories/gacha_trades.py` | One card, search (autocomplete) and `trade_gacha_cards` (any number of cards on each side, all or nothing, coins included). |
| `repositories/economy.py` | Coins: balance, `add_coins`, `take_coins` (checks the balance in the same query: never negative, no double spending), `transfer_coins` (`/pay`), `claim_daily` (once every 20 h; the streak goes on if the last one is less than 48 h old, or less than 72 h with a streak shield). |
| `repositories/perks_more.py` | Coin boost, doubled `/daily`, badges, golden poster. |
| `repositories/xp_games.py` | `cap_game_xp`: game XP counted per member and per day, never over the cap. |
| `repositories/perks.py` | Shop effects: `add_xp_boost` (extends an active boost, keeps the strongest multiplier), `get_xp_multiplier`, `add_streak_shield`, colour role and custom crime (`MemberPerks`). |
| `repositories/economy_games.py` | `earn_game_coins` (game earnings capped per day), `get_wallet` (balance, rank, streak), `get_richest`. |
| `repositories/shop.py` | Shop items, `buy_shop_item` (all or nothing: item still for sale, stock, balance), `refund_shop_purchase`, expired temporary roles (old purchases). |
| `repositories/inventory.py` | `log_reward` (keeps the last 30 per member), `get_rewards`, `get_boosts` (active XP and coin boosts with their end), `reset_economy` (`/reset-economy`: deletes the wallet, boosts and history of a member or the whole server; customisation and gacha cards stay). |
| `repositories/music_history.py` | `add_music_history` (keeps the last 200 per server), `get_music_history`. Table `MusicHistory` in `schema_music.py`. |
| `repositories/bonus.py` | `take_spin` (`/roue`: free spin every 20 h first, then bought spins, else the next free time), `add_spins`, `add_double_wins`, `use_double_win`, `add_gacha_tickets`, `use_gacha_ticket`. |
| `repositories/audit.py` | `AuditLog` (who changed what, from Discord or the website) + `CommandStats` (uses per command). |
| `repositories/xp/members.py` | `ensure_members`: adds many members at once. |
| `repositories/webtoons.py` | Webtoons table: list / add / update / delete. |
| `repositories/gifs.py` | Gifs table: list / add / update / delete. |
| `repositories/bot_commands.py` | `BotCommands`: the bot's slash commands (name, description, module, staff), rewritten at start-up; the website reads it. |
| `repositories/bot_runs.py` | `BotRuns`: one row per start; a run without `StoppedAt` = the bot crashed; counts the starts of the last 10 minutes (restart loop); keeps the last error. |
| `repositories/backup.py` | `dump_tables`: every table (except the website sessions) as CSV, in a zip. |
| `repositories/streamers.py` | Streamers table: list / add / update / delete + save live status. |
| `repositories/xp/queries.py` | Read XP: a user's XP, level, and the full leaderboard. |
| `repositories/xp/reset.py` | `reset_user_xp`, `reset_guild_xp` (returns the members who had XP, to remove their level roles). |
| `repositories/xp/rank.py` | A user's rank position + `get_xp_stats` (progress toward next level). |
| `repositories/xp/writes.py` | Add XP / set XP. Contains the level formula `compute_level` (`floor(sqrt(xp / 10))`). |
| `repositories/playlists/manage.py` | Create / delete / rename a playlist. |
| `repositories/playlists/user.py` | A user's playlists, or one playlist of a user. |
| `repositories/playlists/guild.py` | All playlists of the server, or one by name. |
| `repositories/playlists/tracks.py` | Read the tracks of a playlist + add one track. |
| `repositories/playlists/remove.py` | Remove one track and shift the positions of the following ones. |
| `repositories/playlists/bulk.py` | Add many tracks at once (used by `/playlist-import`). |

### `services/` – non-Discord helpers

| File | What it does |
|---|---|
| `xp/service.py` | `XPService`: gives XP per message with a cooldown, skips ignored channels/categories (all set on the website, defaults in `shared/modules.json`), calls `announce_level_up` on a level-up (with the economy's level-up coins, if on). |
| `xp/announce.py` | `announce_level_up`: level roles, then the server's level-up message with the level-up card image, in the XP channel (or the current channel); if the card fails, the old embed (avatar thumbnail, roles field). |
| `game_gain.py` | `game_gain_text`: the coins line under a game result (« 💰 +15 🪙 »), or « 🔒 daily cap reached » when `gameDailyCap` blocked the whole gain; same message in every game that pays (hangman, rps, quiz, emoji quiz, anagram, blind test). |
| `pot_server.py` | Started by `main.py`: the YouTube « PO token » server (bgutil, copied into the Docker image at `/opt/bgutil`, run with Deno on 127.0.0.1:4416 only). The yt-dlp plugin `bgutil-ytdlp-pot-provider` finds it on its own. Logs whether it answers; outside Docker it does nothing. |
| `resets.py` | `reset_xp` (XP and level to 0, level roles removed), `reset_economy`, `reset_gacha` (characters, market sales, trios, rolls, claim cooldown) and `reset_timers` (only /gacha rolls and claim cooldown; characters and free rolls stay), for one member or the whole server; shared by the commands and the website (`bot_api/resets.py`). |
| `economy.py` | The server currency, used by the economy cog, the games, the gacha and level-ups: `economy_options` (None if the module is off), `coins()` (« 1 250 🪙 »), `reward_game` (capped per day), `reward_level_up`, `place_bet` (takes the bet or the price, explains why not), `settle_bet` (bet doubled, refunded or lost), `pay_back` (casino). Each win first uses a « Double ou rien » charge if the member has one (`double.py` `double_gain`: game coins doubled outside the daily cap, or the profit of a won bet). |
| `xp/rewards.py` | `apply_level_roles`: gives the level reward roles (stacked or only the highest) and removes the ones no longer reached (XP lowered or reset), if the `roles` module is on. |
| `commands_catalog.py` | `list_commands(tree)`: every slash command with its module (from its cog) and whether it is staff-only. |
| `modlog.py` | Sends moderation/log embeds to the logs channel (`send_log`) and remembers bans made by the bot (so they're not logged twice). |
| `guild_settings/service.py` | `GuildSettingsService` (`bot.guild_settings`): cached reads of a server's config – `is_enabled(guild, "music")`, `channel_for(guild, "music")`, `options(guild, "xp")` (defaults in the server's language), `language(guild)` – and `listen()` (PostgreSQL `NOTIFY` from the website empties the cache). The cache is also reread after 60 s, in case a notification is missed. |
| `guild_settings/listener.py` | `SettingsListener`: the `LISTEN guild_settings_changed` connection, reopened if Railway drops it. |
| `permissions/catalog.py` | Loads **the list of modules** (cogs, needed permissions, channel) and of every permission with *why* the bot needs it from `shared/modules.json` (edit that file: the website uses it too). |
| `i18n/__init__.py` | `t(language, "card.level", level=7)`: a bot text in French or English (`locales/`). |
| `i18n/command_names.py` | Reads and checks `shared/commands.json`: `command_name`, `command_description`, `slash` (« /pieces ajouter ») for the help menus. |
| `alerts/owner.py` | `OwnerAlerts` (`bot.alerts`): DMs to the application owner; the same error is sent at most once per 10 minutes. |
| `alerts/startup.py` | The start-up alert text: previous run crashed, restart loop. |
| `permissions/checker.py` | Checks which permissions the bot has / misses, builds the minimal invite permissions. |
| `twitch/client.py` | `TwitchService`, built from the 3 pieces below. |
| `twitch/auth.py` | Gets and caches the Twitch access token, builds request headers. |
| `twitch/request.py` | Generic GET request to the Twitch API (retries once if the token expired). |
| `twitch/api.py` | `get_stream` (is someone live?), `get_user`, `user_exists`. |
| `images/service.py` | `ImageService`: `generate_rank_card`, `generate_leaderboard_card`, `generate_profile_card`. |
| `images/robot.py` | Pastes a robot pose from `assets/crapule/robot_fond_transparent/` so that **its fingertip lands exactly on a point** (fingertip coordinates measured in each image: `FINGERTIPS`). |
| `images/drawing.py` | Shared drawing helpers: round avatar with a thick black outline, text that shrinks/truncates to fit, centred text. |
| `images/rank_card/card.py` | `/rank` card: avatar + name + rank, level, XP bar; the robot stands on the bar and points at the end of the progress (left-arm pose under 50 %, right-arm pose above, so it never leaves the card). |
| `images/rank_card/avatar.py` | The coloured status dot (online, dnd, ...). |
| `images/leaderboard_card.py` | `/leaderboard` image (top 10): the robot raising a bottle points at #1, the laughing robot points at the last one. |
| `images/welcome_card.py` | Welcome / goodbye card: `assets/crapule/cartes/bienvenue.png` / `au_revoir.png` + avatar, name and a message under it. |
| `images/avatar.py` | Downloads a user's avatar. |
| `images/fonts.py` | Loads fonts (with fallback): DejaVu Sans, and the western font Rye (`get_western_font`, OFL licence) for the WANTED poster. |
| `images/profile_card/card.py` | `/profile` card (western WANTED poster) (800×1180): sepia photo, name, a fixed random crime per member and server, bounty from XP and level (`bounty`), level, rank and join date; "PUBLIC ENEMY No. 1" stamp for #1. |
| `images/levelup_card.py` | Level-up card (1100×420), same western style as `/profile`: sepia photo, « NIVEAU 12 », name, new reward roles, progress bar to the next level, the robot cheering with its bottle. |
| `images/profile_card/paper.py` | Poster decor: aged paper, frame and nails, sepia photo, red stamp, bullet holes. |
| `images/paths.py` | Path to the `assets/` folder. |
| `images/storage.py` | Saves the generated image to a temporary PNG file. |

### `bot_api/` – internal API for the website

A small aiohttp server (port `BOT_API_PORT`, default 8080), started only if `BOT_API_TOKEN` is set. Every call needs `Authorization: Bearer <BOT_API_TOKEN>`; on Railway the website reaches it through the private network.

| File | What it does |
|---|---|
| `server.py` | Token check, error → JSON (`LookupError` 404, `ValueError` 400), start-up. |
| `health.py` | `GET /health`: online, latency, uptime, servers, members, voice connections, deployed commit. |
| `previews.py` | `GET /preview/welcome`, `/preview/rank` and `/preview/profile`: the real cards, with the member's real avatar (website previews). |
| `music.py` | `GET /music/search` (YouTube, else SoundCloud) and `/music/playlist` (tracks of a YouTube playlist) for the website's playlist tab. |
| `resets.py` | `POST /reset/xp`, `/reset/economy`, `/reset/gacha` and `/reset/timers` (`{guild, user?}`): the website's « Remises à zéro » tab (server owner only, checked by the website), same code as the commands (`services/resets.py`). |
| `clips.py` | `POST /clips/upload?guild=&user=&seconds=&title=&game=` (body: the mp4): a clip sent by the PC program `tools/medal-watcher`, through the website, which checked the upload key (`CLIP_UPLOAD_KEYS`) and chose guild and member from it. The video is streamed to a temp file (100 MB max), posted by `services/clips/upload.py`, then deleted. Refusals come back as 400 with the translated message. |
| `gacha.py` | Website market: `POST /gacha/sell`, `/gacha/cancel`, `/gacha/buy` `{guild, user, character, price}` (the website checked the login and the membership). Sales and purchases are announced in the gacha channel; refusals come back as 400 with the translated message. |

### `events/` and `utils/`

| File | What it does |
|---|---|
| `events/messages.py` | Called on every message → gives XP through `XPService`. |
| `utils/checks.py` | `@requires_permissions(manage_guild=True)` (staff commands, Discord permissions) and `@channel_only("music")` (command allowed only in the channel chosen for that module in `/setup`) + their error types. |
| `utils/options.py` | `option(interaction, "membre")`: reads another option during an autocompletion, whatever its name on Discord (renamed per language). |
| `utils/clock.py` | `PARIS` time zone (night status, nightly backup). |
| `utils/templates.py` | `fill_template`: replaces `{user}`, `{server}`, `{count}`, `{level}`… in admin-written messages (never crashes). |
| `utils/audit.py` | `audit(interaction, action, ...)`: writes a line in the change history. |
| `utils/permanent_message.py` | Creates or updates a bot message that stays in a channel (help menu, webtoon list) and remembers its ID in the DB. |

---

## 4. The cogs (features)

Every cog folder has an `__init__.py` (with `setup`) and a `cog.py` (the final class).
Only the other files are listed below.

### `cogs/stats/` – server activity (always on)

| File | What it does |
|---|---|
| `cog.py` | Counts messages, voice minutes (members in voice, bots and AFK excluded, every minute), joins and leaves, per server and per hour. Only numbers, no message content. Written once a minute; kept 400 days. Read by the site's Statistics tab. |
| `counter.py` | In-memory counters; given back if the database write fails. |

### `cogs/onboarding/` – installation, `/setup`, `/permissions`
| File | What it does |
|---|---|
| `cog.py` | `OnboardingCog`; prints the minimal invite link at start-up, keeps the welcome button working after a restart. |
| `welcome.py` | When the bot joins a server: welcome message + permission check in the best channel (or DM to the owner). |
| `embeds.py` | Permission report (OK / Manquante / Non nécessaire + why), per-module warnings, `/setup` summary. |
| `slash/setup.py` | `/setup` (needs "Gérer le serveur"). |
| `slash/permissions.py` | `/permissions` – report + a link that grants only the missing permissions of the enabled modules. |
| `views/session.py` | `SetupSession` (state of one `/setup`) + `start_setup`, shared by `/setup` and the welcome button. |
| `views/modules.py` | Step 1: choose modules (each one shows the permissions it needs). |
| `views/channels.py` | Step 2: one channel per module, one module at a time. |
| `views/confirm.py` | Step 3: summary + missing permissions, saves and fires `on_guild_configured`. |
| `views/welcome.py` | The persistent "Configurer le serveur" button. |

### `cogs/general/` – help menu
| File | What it does |
|---|---|
| `cog.py` | `GeneralCog` + its error handler; refreshes every help menu after a start-up where the commands changed. |
| `help_message.py` | Builds the help menu **from the code**: public commands of the enabled modules, one section per module. |
| `slash/help.py` | `/help` (refresh the menu). |
| `slash/help_admin.py` | `/help-admin`: private message (only the member sees it) with the admin commands their roles allow, per enabled module (`/setup`, `/permissions` under « Configuration »). The owner and Administrator see them all. |

Nothing to add by hand: a new command appears in `/help` and on the website as soon as the bot restarts (all help menus are refreshed when the command list changed).

### `cogs/gifs/`
| File | What it does |
|---|---|
| `autocomplete.py` | Suggests GIF names while typing. |
| `slash/send.py` | `/gif` – sends a saved GIF. |
| `slash/add.py` | `/add-gif`. |
| `slash/edit.py` | `/update-gif`, `/delete-gif`. |

### `cogs/krosmoz/` – Dofus / Wakfu universe (module Krosmoz)
| File | What it does |
|---|---|
| `gods.py` | `/dieu`: the Twelve with their bonus and number of disciples; a menu to become a disciple (table `GodFollowers`, `repositories/gods.py`). One change every `changeDays` days (the first choice is free). |
| `cog.py` | Rubilax: when a message contains « rubilax », the Shushu answers with a sarcastic line (once every 20 s per channel, option `rubilax`). |
| `services/gods.py` | The Twelve and what each one improves, in % set on the website (`godIop`, `godCra`…): Iop rock-paper-scissors coins, Crâ quiz coins, Féca daily game coin cap, Osamodas shorter gacha claim delay, Enutrof wheel coins, Sram coins when someone draws your gacha character, Xélor more time in the quizzes you start, Ecaflip casino/coin flip/dice profit, Eniripsa /daily, Sadida game XP, Sacrieur part of lost bets given back, Pandawa blind test coins. `with_bonus(bot, guild, user, power, amount)` is called where these gains are paid. |
| `services/bets.py` | `settle_bet` and `pay_back` (moved from `services/economy.py`): end of games with a bet, with the Ecaflip / Iop / Sacrieur bonus and a possible Rubilax comment on a loss. |
| `services/rubilax.py` | Rubilax's lines (fr / en): `called_line` and `failure_quip` (chance `rubilaxChance` % after a quiz nobody found or a lost bet). |

### `cogs/quests/` – daily and weekly quests (module Quêtes)

| File | Role |
|---|---|
| `cog.py` | Counts messages (one every 15 s per member at most) and voice minutes (every 5 min, not bots, not the AFK channel, not deafened members). Prunes old progress once a day. |
| `command.py` | `/quetes [membre]`: today's and this week's quests with progress bars, reset times and rewards. |

The logic lives in `services/quests/`:

| File | Role |
|---|---|
| `catalog.py` | Loads and checks `shared/quests.json` (the quests, editable by hand: key, action counted, emoji, module needed, daily and weekly goals, fr/en text with `{target}`; `ACTIONS` = what the bot can count). Paris-time periods (`d:2026-12-23`, `w:2026-W52`) and `pick`: 3 daily + 3 weekly quests with different actions, only from enabled modules. |
| `tracker.py` | `track(bot, guild_id, user_id, action, amount, channel)` advances every current quest with this action. Called by games (`services/xp/games.reward_game_xp`), casino (`services/bets`), gacha (roll, new card, Epic+, fusion, trade), `/daily` and `/roue`. Never raises. A period's quests are drawn once and frozen in `QuestPicks` with their goals (`fix_quest_picks`), so editing the JSON only changes the next ones. |
| `rewards.py` | Coins (Economy on) and XP (XP on) set on the site, the once-a-day bonus for all 3 daily quests, announcement in the quests channel (or where the quest was finished). |

Progress is in `QuestProgress` (`repositories/quests.py`: `advance_quest` completes a quest only once, even with concurrent calls). The site reads the quests through the bot API `GET /quests`.

### `cogs/clips/` – Medal clips (module Clips)
Post Medal clips in the clips channel (module and channel chosen in the website's General tab). Two ways:
`/clip lien debut fin [titre]` (a part of a shared Medal clip), or automatically: `tools/medal-watcher` on the member's PC watches Medal's clips folder, cuts each new recording (its last 30 s: a Medal clip ends when the key is pressed, right after the action) and sends it to the website (`POST /api/clips/upload` with a personal key).

| File | What it does |
|---|---|
| `cog.py` | `/clip`: answers privately (the cutting takes up to a minute), then gives the link of the posted clip. Without a clips channel set on the website, posts in the channel of the command. |
| `services/clips/medal.py` | `resolve`: the Medal share link → title, length, direct mp4 link (yt-dlp, MedalTV extractor); only `medal.tv` links. `parse_time` (« 12 », « 0:12 », « 1:05:30 »), `clock`. |
| `services/clips/encode.py` | `cut`: FFmpeg cuts the part and re-encodes it (H.264 + AAC) at a bitrate computed from its length and the server's upload limit (`guild.filesize_limit`: 10 MB, 50 MB at boost level 2, 100 MB at level 3), with 15 % margin; lower resolution when the bitrate is low; once more with less bitrate if still too big; refused when it would be unreadable. |
| `services/clips/upload.py` | `post_upload`: a clip from `tools/medal-watcher`: module on, clips channel, recompressed with `cut` only if heavier than the server's upload limit, posted « 🎬 title • game • clip by @member » (`clip.auto_posted`), recorded in `ClipPosts` as `medal:auto`. No daily limit (personal key given by the bot owner). Same lock as `post_clip`. |
| `services/clips/post.py` | `post_clip`: module on, clips channel (and the right to send files there), part length (`maxSeconds` option, 60 s), clips per member per day (`dailyLimit`, 5, 0 = no limit; table `ClipPosts`), then cut and post (« 🎬 title • clip by @member », link to the full clip, nobody pinged). One clip at a time (lock): encoding uses the whole CPU. |

### `cogs/moderation/`
| File | What it does |
|---|---|
| `cog.py` | `ModerationCog` + its error handler. |
| `slash/ban.py` | `/ban`. |
| `slash/kick.py` | `/kick`. |
| `slash/purge.py` | `/purge` – delete many messages. |
| `slash/warn.py` | `/warn`, `/warnings`, `/clear-warnings` ("Exclure temporairement" permission). |
| `slash/timeout.py` | `/timeout` (5 min → 1 week), `/untimeout`. |

Every moderation action is also posted in the logs channel (module `logs`).

### `cogs/welcome/` and `cogs/logs/`
| File | What it does |
|---|---|
| `welcome/cog.py` | Arrival / departure messages (text set on the website) + image card if the bot may attach files. |
| `logs/cog.py` | Logs channel: bans/unbans made outside the bot, deleted and edited messages. |

### `cogs/polls/`
| File | What it does |
|---|---|
| `cog.py` | `PollsCog`, the reaction emojis list, error handler. |
| `slash/poll.py` | `/poll` – creates a poll with reactions. |

### `cogs/roles/`
| File | What it does |
|---|---|
| `cog.py` | `RolesCog`; registers the persistent role buttons (`add_dynamic_items`). |
| `slash/info.py` | `/roles` – shows a user's roles. |
| `slash/level_roles.py` | `/level-role-add`, `/level-role-remove`, `/level-roles`. |
| `slash/panel.py` | `/role-panel` – self-service role buttons (up to 5 here, 25 from the website). |
| `views/role_button.py` | `RoleButton` (`rolepanel:<role id>`): click = take / give back the role. Works for panels posted by the website too, and after a restart. |

### `cogs/xp/`
| File | What it does |
|---|---|
| `slash/rank.py` | `/rank` – generates the rank card image. |
| `slash/reset.py` | `/reset-xp [membre]` (Manage server): resets one member, or the whole server when empty; always asks for a button confirmation (1 min, private); level roles are removed (`services/resets.py`); logged in the website history. Also on the website, server owner only. |
| `slash/profile.py` | `/profile [member]` – western WANTED poster with the member's bounty, and a « See my page » button to their public page on the site (needs `SITE_URL`, can be turned off per server). |
| `slash/leaderboard.py` | `/leaderboard`. |
| `slash/admin.py` | `/add-xp`, `/update-xp` (admin; applies level rewards). |

### `cogs/games/`
| File | What it does |
|---|---|
| `replay.py` | « 🔁 Rejouer » button under the end of every game (coinflip, dice, hangman, quizzes, anagram, casino games, blind test): runs the same command with the same options (same bet) for whoever clicks, once; gone after 15 min. Rock-paper-scissors uses `rps/views/replay.py`: 🪨 📄 ✂️ buttons to play again at once (against the bot: anyone; duel: a rematch for one of the two players). |
| `quiz/command.py` + `quiz/picture.py` + `quiz/obscure.py` + `quiz/rules.py` | `/quiz-perso [difficulte] [image] [univers]`: a random AniList character (top 200 / 1 000 / 5 000), its picture pixelated or blurred (`image`), then sharper every 12 s (3 steps); the first right message wins XP (20 / 40 / 80) and `quizWin` coins, × `quizSpeedBonus` (default 3) if found on the 1st picture, one less on each later picture, never under ×1. Accepted: the full name either way, or one word of it (« luffy »), written exactly (case, accents and punctuation ignored, no typos: `quiz/fuzzy.py`). Uses the gacha's AniList client and XP reward. |
| `quiz/krosmoz.py` + `quiz/krosmoz.json` + `quiz/krosmoz_images/` | `/quiz-perso univers:Krosmoz`: a character of the Wakfu and Dofus series, or a god (hand-written list of 52: name, accepted answers, wiki page). AniList doesn't list these French series, so each character has its picture in `quiz/krosmoz_images/` (downloaded once from the Wakfu wiki, 500 px JPEG; a character without a picture is not drawn), joined in full to the answer. The last 20 characters of a server are not drawn again. |
| `spells/command.py` + `spells/data.py` + `spells/data/*.json` | `/devine-sort [jeu] [trouver]`: the icon of a Dofus or Wakfu spell; the first who types the exact spell name (Dofus) or its class wins `spellWin` coins and `spellXp` XP. Hint halfway through 40 s: the description (Dofus, the spell or class name hidden) or the class letters (Wakfu). Dofus data: 880 spells of 20 classes from DofusDB (names and descriptions in French and English, icons from `api.dofusdb.fr`). Wakfu: 347 spells of 18 classes (class and icon only: French spell names are not published), icons from `static.ankama.com`. The last 60 spells of a server are not drawn again. |
| `draft/command.py` + `draft/challenge.py` | `/draft [adversaire] [mise]`: blind draft against the bot (empty) or a member (Accept / Decline buttons, 60 s; the opponent's bet is taken when they accept, the challenger's is refunded if declined or expired). |
| `draft/pool.py` | Characters of the draft: starting stats in `shared/draft.json` (AniList id, name, anime, image, gacha `rarity` — mythic = AniList top 50, legendary = 51 to 300 —, `strength` `speed` `abilities` `iq` `durability` from 1 to 10), then each server's changes from the website (table `DraftCharacters`, read by `draft_characters`): edited stats or rarity, removed or added characters. `draft_weights`: draw weight of each rarity (`draftWeightMythic`… of the `games` options, Draft tab; default mythic 1, legendary 6, epic 10, rare 12, common 15). |
| `draft/rules.py` | `deck`: weighted shuffle without replacement (a weight-6 character comes out 6 times more often than a weight-1 one). `Draft`: each player in turn gets the next character and puts it on a free stat without seeing its stats (final; one skip per player). The bot picks the free stat where the character beats the pool average the most (with some noise). `compare` / `winner`: most stats won, then the total. |
| `draft/view.py` + `draft/embeds.py` + `draft/payout.py` | One button per free stat + Skip; 2 min without a click fills the rest at random. Result stat by stat, then bet (`settle_bet` against the bot, winner takes both bets between members) or `draftWin` coins and `draftXp` XP for the winner; Replay button against the bot. |
| `draft/ending.py` + `draft/board.py` + `draft/portraits.py` | End of a draft: quests (`draft` for every human player, `draft_win` and `games` for the winner; `casino` for each player of a duel with a bet), result embed, payout, and a PNG "face to face" board (for each stat, both characters' AniList pictures framed in their rarity colour, the values, the winner in green). Pictures are cropped to portraits and kept in memory (300 at most). The click is deferred first because the picture can take more than 3 s; if it fails, the result stays as text. While drafting, the revealed character is shown big (embed image). |
| `words/rounds.py` | Shared by the guessing games (character quiz, emoji quiz, anagram): `wait_answer` (first exact answer while a background task runs: sharper picture, hint), `reward_winner` (✅, XP, coins: `quizWin`, `emojiWin` or `anagramWin`), `hint`. One guessing game per channel (`quiz_channels`), in the games channel. |
| `words/emoji_quiz.py` + `words/emoji_list.py` + `words/emoji_animes.json` | `/quiz-emoji`: three emojis, an anime to name (hand-written list of about 100 animes: title + accepted other titles, written exactly, and 4 different emoji lines each). Hint (first letters) halfway through 40 s. Per server, the table `EmojiQuizHistory` (`repositories/emoji_quiz.py`) remembers what was shown. The anime drawn is not among the last 3/4 of animes shown. Its emoji line is one never shown on that server, or else the one shown longest ago, so never the same as the previous time. |
| `words/anagram.py` | `/anagramme`: the scrambled name of one of the 300 most liked AniList characters; only the full name is accepted, words in the order shown (one-letter words optional: `quiz/picture.py` `full_name_answers`), not the first name alone; the anime is given as a hint halfway through 45 s. |
| `casino/` | Bet games against the bot (the bet is required, taken by `place_bet`, paid back by `services/economy.py` `pay_back`). Payouts set on the website (Economy tab): `blackjackBonus`, `slotsJackpot`, `slotsPair`, `higherLowerEdge`. `base.py` `CasinoView`: only the player clicks, settled once, then « Rejouer »; ends by itself after 2 min. `cards.py`: playing cards (drawn by `services/images/playing_cards.py`: blackjack table, higher-lower row with the last 7 cards, the current one circled in gold). `CasinoView.files()`: images attached again at each move. |
| `casino/blackjack.py` + `blackjack_view.py` | `/blackjack mise`: Hit / Stand / Double (first two cards only, takes the bet again); dealer draws to 17; win ×2, blackjack ×2.5, tie refunded; a blackjack dealt to the player or the dealer ends the hand at once (like a casino peek); on timeout the player stands. The table is a picture of real cards (`services/images/playing_cards.py`), redrawn at each card; the dealer's second card is face down until the end. While playing, a hand with an ace counted 11 shows both values (`cards.py` `hand_label`: « 10 / 20 »), the final value at the end. |
| `casino/slots.py` | `/slots mise`: three weighted reels that stop one by one; three of a kind ×2 to ×10, 💎 jackpot ×50, a pair ×1.5 (players get back ~89 % over time, `tests/test_casino.py`). |
| `casino/higherlower.py` + `higherlower_view.py` | `/higherlower mise`: guess if the next card is higher or lower (same rank redrawn); each right guess multiplies the win by 0.95 × 12 / winning ranks; a wrong guess loses all; cash out at any time (on timeout: cashed out). |
| `errors.py` | Error handler for all games (wrong channel, ...). |
| `simple/dice.py` | `/dice [sides] [mise]`: with a bet, the bot rolls too, the highest wins (bet doubled, draw refunded). |
| `simple/coinflip.py` | `/coinflip [choix] [mise]`: bet on heads or tails, doubled if right. |
| `rps/commands/rps.py` | `/rps` – rock-paper-scissors, decides vs bot or vs user. |
| `rps/commands/vs_bot.py` | Game against the bot (optional bet; a win without a bet gives `rpsWin` coins). |
| `rps/commands/vs_user.py` | Sends a challenge to another member (optional bet, taken from the challenger at once). |
| `rps/views/stakes.py` | Duel coins: the opponent's bet when they play, the winner takes both, draw or timeout refunds. |
| `rps/views/challenge.py` | The 3 buttons (Pierre / Papier / Ciseaux). |
| `rps/views/play.py` | What happens when a player clicks + result message. |
| `rps/views/lifecycle.py` | Who may click + what happens on timeout. |
| `rps/views/utils.py` | Winner logic, names and emojis. |
| `hangman/commands/hangman.py` | `/hangman` – starts a game; `finish_hangman` (end, `hangmanWin` coins for the winner, replay button). |
| `hangman/commands/listener.py` | Listens to messages in the games channel during a game. |
| `hangman/commands/letter.py` | Handles a guessed letter. |
| `hangman/commands/word.py` | Handles a guessed full word. |
| `hangman/logic/game.py` | `HangmanGame`: the game state (word, letters, lives, win). |
| `hangman/logic/embed.py` | The hangman embed (drawing, letters, lives). |
| `hangman/logic/words.py`, `words.json` | Everyday words (no accents), French or English depending on the bot language (General tab): `random_word(language)`. |

### `cogs/gacha/` – anime character gacha (module Gacha)

Exclusive: each character belongs to one member per server (`database/schema_gacha.py` moved the old collections over: the first owner keeps it, the others and the duplicates were refunded in coins, noted in `/inventory`).

| File | What it does |
|---|---|
| `cog.py` | `GachaCog` (all the commands below). |
| `draw.py` | `_pick` (a character of a rarity; `free_only`: one nobody has), `draw` and `draw_pack`: purchases (premium, shop, packs) give a free character directly. |
| `claim.py` + `claim_roll.py` | `/gacha` rolls: `roll_for_claim` shows the character with a « Claim » button (first click in the channel wins; the website can give the roller `claimPrioritySeconds` of priority, 0 by default; `claimCooldownMinutes` between two claims per member; XP to the claimer). A character already taken shows its owner instead, who earns `takenOwnerCoins`; the roller gets `takenRollerCoins` (economy on). Unclaimed: it stays free. |
| `timers.py` | `/claim [membre]`: when the member can claim again (now, or a Discord relative time + clock time). `/timers [membre]` (`/delais` in French): next claim, /gacha rolls left and when they all come back, free /gacha rolls, and with the economy module /daily and the free /roue spin (+ bought spins). Both answer privately (ephemeral), no channel restriction. |
| `roll.py` | `/gacha`: `rollsPerCooldown` rolls per member (5 by default) every `cooldownMinutes` (60 by default), both set on the website; the period starts with the first roll, then all rolls come back. Draws a rarity, then a character in that rarity's popularity range, to claim (`claim_roll.py`). If AniList fails, the roll is given back. On cooldown, a free roll won on the wheel is used first (the cooldown doesn't move; given back if AniList fails), otherwise a « Tirer maintenant » button (economy: `gachaSkipPrice`). The skip button and the free roll also go through the claim. |
| `collection.py` + `pages.py` + `anime_pages.py` + `collection_lock.py` | `/collection [membre] [anime]`: without `anime`, page 1 sums up the collection by anime (« ONE PIECE · 5 perso(s) », 🏆 when the legendary trio is gathered), then the characters, rarest first, 15 per page. With `anime` (autocomplete: the member's animes): his characters of that anime, the legendary trio (✅ his, 🔁 someone else's with a mention, ⬜ free) and « Chez les autres » (who has the other characters of that anime, to `/trade`). 🔒 button (own collection, character pages): a private menu locks or unlocks the page's characters (`GachaCards.Locked`, marked 🔒); locked ones are not offered by /fusion, and a trade or sale unlocks them (the card row is recreated). |
| `trio.py` + `anime_info.py` | Legendary trio: the anime's 3 best-ranked characters among the 5 000 gacha cards (ranking copy, `ranking_trio`; none when the anime has fewer than 3 cards, « Trio légendaire : aucun »); `anime_info.py` only gives the title and cover. Cached trios are rebuilt from the ranking copy once it is complete (`sync_anime_trios`, after each ranking refresh), so a trio never holds a character that cannot be drawn. `check_trios` runs after every claim, draw and fusion (`roll._reward`) and both sides of a trade; the first time a member holds all 3, `trioCoins` (gacha option, 1 500 by default, economy on) and an announce with the anime's cover. Once per member and anime (`GachaTrios`). `anime_info`: cover + trio from `GachaAnimes`, else AniList (`Character → media → characters`), saved; `fill_animes` fills the animes of all cards in the background (20 every 10 min, AniList limit) so the website has them. |
| `tiers.py` + `tier_rewards.py` + `tier_badges.py` | Anime collection tiers (`tiers` in `shared/gacha.json`: Bronze, Silver, Gold, Diamond), thresholds and perks set on the website (`tier<Tier><Bonus>` gacha options, 0 = off). Perks on that anime: `Affinity` (`affinity.py`: % chance a /gacha lands on a free character of one of the member's animes, same rarity), `Priority` (the anime's #1 can also claim during these seconds, `claim_rules.priority_refusal`), `Royalty` (extra coins when someone rolls one of their characters), `FusionAnime` / `FusionJump` (`fusion_rules.favorite`: 5 characters of one anime give one of that anime, or skip a rarity, never up to mythic), `ClaimCut` (% shorter claim cooldown), `Quiz` (% more coins in quizzes about the anime, `rounds.quiz_bonus`). `check_tiers` runs with `check_trios`: the first time a tier is reached, `Coins` / `Tickets` (free /gacha rolls) / `Spins`, quest action `anime_tier` and an announce with the new title. `tier_badges`: tier emoji and 👑 in /collection, titles, standing on an anime page. |
| `anime_top.py` + `collection_card.py` | `/top-anime [anime]` (`/topanime`): biggest collectors of an anime with their tier (👑 for the #1 from the first tier), or without an anime the #1 of every anime. `collection_card`: PIL image for `/collection anime:…` (cover, title, the member's characters with rarity frames, 24 max). |
| `card.py` | `/card perso [membre]`: one character of a collection, with its picture and date obtained. |
| `trade.py` + `trade_builder.py` + `trade_coins.py` + `trade_view.py` | `/trade membre` (only option): opens the whole trade privately for the author (`TradeBuilder`, 5 min): two menus tick the characters given and the ones wanted (25 per page, ◀ ▶, no limit), 💰 (economy on) opens a window to type the coins given (`CoinsModal`: whole number, checked against the balance; 0 removes them), 📨 needs at least one card or coins given. The public offer (`TradeView`) lists each side (« … et N autre(s) » past one embed field; nothing wanted: a gift); the other member accepts or declines (5 min), the author can cancel. Everything moves in one database transaction (`trade_gacha_cards` with lists), or nothing if a card is gone or coins are short; trios, tiers and the trade quest are checked for both members. |
| `reset.py` | `/resetgacha [membre]` (Manage server): resets one member's collection, or the whole server's, after a button confirmation; characters become free again (`services/resets.py`); logged in the website history. Also on the website, server owner only. |
| `reset_timers.py` | `/resetdelais [membre]` (Manage server): gives back one member's /gacha rolls and claim right away, or the whole server's; no confirmation since nothing is lost (`services/resets.py`); logged in the website history. Also on the website (« Remises à zéro » tab), server owner only. |
| `fusion.py` + `fusion_view.py` + `fusion_rules.py` | `/fusion rarete`: 5 different characters of a rarity → a free character of the rarity above (up to legendary: legendary and mythic cannot be fused, mythics only come from rolls); the 5 become free again. Private confirmation: with more than 5 cards of the rarity, a menu picks which 5 (the 5 least popular are picked at first; 25 per page with ◀ ▶; never more than 5). One transaction (`gacha_fusion.py`). Not counted as a roll. Locked characters (🔒 of /collection) are left out, and a fusion fails if one was locked meanwhile. |
| `market.py` + `market_core.py` + `market_view.py` | Market (economy on): `/vendre perso prix` puts a character up for sale at a fixed price (again: new price) and posts the sale with a « Acheter » button (`BuyButton`, a persistent `DynamicItem` `gacha:buy:<character>:<price>`: never expires; refused if the price changed); `/annuler-vente`; `/marche [recherche]` lists the sales (10 per page, a menu to buy with a confirmation). `market_core.buy` is shared by the button, `/marche` and the website: coins to the seller, card to the buyer (all or nothing), announce, trio check. A sale whose card left the seller (trade, fusion) is dropped. |
| `top.py` | `/top-gacha [classement]`: collection value (rarity points from `shared/gacha.json`: common 1, rare 3, epic 10, legendary 30, mythic 100) or legendary trios gathered. Same rankings on the website's Gacha tab. |
| `best.py` + `best_command.py` | `/meilleures-cartes [rarete]`: the best gacha cards (AniList characters by favourites, ranks 1 to 5 000), 10 per page with ◀ ▶, each with its rank, rarity and owner on the server (`gacha_owners`) or « free ». `rarete` jumps to the first rank of a rarity. One AniList request per page, kept 6 h in memory. |
| `ranking.py` | Background task started in `cog_load`: copies the AniList ranking of the 5 000 gacha cards into `GachaRanking` in blocks of 50 (one request every 4 s), then refreshes blocks older than 24 h. AniList cannot tell a character's rank, so this copy is what search uses. After each refresh, owned cards take the copy's anime (`sync_card_animes`: fixes cards drawn with an older anime, such as a cameo). |
| `search.py` | `/chercher-carte recherche` (autocomplete): cards whose name or anime contains every word (`search_ranking`), best rank first, with rarity and owner. One card found (or one exact name) shows it big with its image. Also used by the site via the bot API `GET /gacha/search`. |
| `paid.py` | Paid with coins (economy module): the skip-the-cooldown button, and `/gacha-premium` (Rare or better guaranteed, `gachaPremiumPrice`); refunded if AniList fails. |
| `choices.py` | Character autocomplete (own collection, or the chosen member's) and name typed by hand → character. |
| `rarity.py` | Rarities from `shared/gacha.json` (also shown on the website): popularity rank range, XP, ranking points, colour. Chances are a per-server setting (`chanceMythic`… in the gacha options, defaults in `shared/modules.json`, must add up to 100 %): `guild_chances` then `roll_rarity` / `roll_rarity_at_least`. |
| `anilist.py` | Character at a given popularity rank from the public AniList GraphQL API (no key; only the top 5,000 can be reached). A character's anime (`main_media`) is their most popular work where they are not a mere BACKGROUND extra (Saiki and Kuroko have a cameo in Assassination Classroom). |
| `franchises.py` | Series split into seasons or parts grouped as one anime (`shared/anime_franchises.json`: title prefixes, with exceptions for sequels with other heroes and spin-offs): « JoJo's Bizarre Adventure: Golden Wind » counts for « JoJo's Bizarre Adventure » in the collection, tiers and trio. The trio of a grouped series spans all its parts. At startup (`fill_ranking` → `regroup_animes`), owned cards and the ranking copy are renamed to their series name right away, without waiting for AniList. |

### `cogs/economy/` – server currency (module Économie)

Amounts and prices are set on the website (Économie tab, defaults in `shared/modules.json`). The games, the gacha and level-ups use `services/economy.py`.

| File | What it does |
|---|---|
| `cog.py` | `EconomyCog` (the commands below) + the wild chest and temporary roles loops. |
| `daily.py` | `/daily`: `dailyAmount` + `streakBonus` per streak day (up to `streakMax`). |
| `wallet.py` | `/balance [membre]` (balance, rank, streak, shields, wheel spins, Double ou rien), `/richest` (top 10 still on the server). |
| `inventory.py` | `/inventory [membre]`: balance, items in reserve (shields, doubled `/daily`, wheel spins, Double ou rien), active boosts, customisation (colour, crime, golden poster, badges) and the latest rewards (`RewardLog`, written by `purchase.py`, `wheel.py`, `chest.py`). The gacha collection stays separate. |
| `reset.py` | `/reset-economy [membre]` (Manage server): like `/reset-xp`, button confirmation (1 min, private), logged in the website history. Also on the website, server owner only. |
| `wheel.py` | `/roue`: one free spin every 20 h, then the bought spins (`wheel_spin` item). Shows a real wheel with every slot (`services/images/wheel_image.py`: GIF that spins about 3 s and stops on the prize, played once), then the stopped wheel (PNG) with the prize. |
| `prizes.py` | Wheel slots (`WHEEL`: coins ½ / ×1 / ×2 of `wheelCoins`, ×2 coin boost for 1 h, free `/gacha` roll kept in reserve, streak shield, Double ou rien, `wheelJackpot`) and wild chest loot (`chestCoins` ×0.5 to ×2, plus an item with `chestItemChance` %). An item that can't be given (gacha module off) becomes coins. |
| `chest.py` | Wild chests: notes the channels where members talk; every minute, a server whose `chestChannels` had a message in the last 30 min gets a chest about every `chestEveryMinutes` (0 = never, 5 min at least). First click wins; it vanishes after 10 min. |
| `pay.py` | `/pay membre montant` (all or nothing), `/add-coins`, `/remove-coins` (admin, never below 0), `/reset-crime` (admin: erases a custom crime). |
| `shop.py` + `shop_pick.py` + `purchase.py` | `/shop [article] [offrir_a]`: without `article`, the items for sale and a menu to buy, only visible to the member who asked (no spam in the channel); with `article` (suggested while typing), buys it right away, for yourself or as a gift. Checks first (`precheck`), pays, applies the item, refunds if it fails; every purchase is also announced in the shop channel chosen in `/setup`. |
| `effects.py` | `precheck` (before paying: module on, badge already owned, not giftable…) and `apply`, which calls the item kind's handler with a `Purchase` (`context.py`: payer, receiver, item). |
| `give_basic.py` | XP boost (message XP multiplied, `services/xp/service.py`), XP pack, guaranteed gacha roll (`GachaCog.draw`), streak shield, colour, crime. No more roles or admin-handled rewards: the bot gives everything itself. |
| `give_more.py` | Mystery chest (`LOOT`: coins, XP, character, shield, jackpot ×5), roll pack (`GachaCog.draw_pack`, failed rolls refunded), coin boost (game earnings and daily cap, `services/economy.py`), doubled `/daily`, badge (shown by `/profile`, `/balance`, the website), golden WANTED poster (`profile_card/paper.py` `gilded`), wheel spins, Double ou rien charges. |
| `describe.py` | One line per item kind, under its name in `/shop`. |
| `custom.py` + `modals.py` | Colour (hex code → personal role placed just under the bot's role) and WANTED crime (60 characters, shown by `/profile` and the website card): the member types it in a window, pays when submitting. |
| `expiry.py` | Every minute: removes the temporary roles bought at the shop (before roles left it) whose time is up. |

### `cogs/blindtest/` – voice blind test (module Jeux)

| File | What it does |
|---|---|
| `start.py` | `/blindtest [manches] [playlist] [theme] [artiste]` (theme with suggestions): checks (voice, no game or music running), picks the songs, joins the voice channel, starts the game. |
| `cog.py` | `/blindtest-stop` (the starter or a moderator) + `bot.blindtests` (running games; `/play` and `/playlist-play` wait for the end). |
| `game.py` | `BlindtestGame`: runs the rounds, gives `blindtestXp` XP per point (XP tab of the website, default 25; daily game XP cap; level-up included), final scoreboard (and `blindtestPoint` coins per point, economy), leaves the voice channel. |
| `round.py` | One round: plays 15 s of the next playable song, announces the goal, waits up to 25 s. Messages are collected from the moment the clip starts (a fast answer before the announcement counts), and a message sent before the end but delivered up to 2 s later still counts (its Discord send time decides). A catalog song (anime / Disney) has two parts: the work (anime or film, +0.5 pt) and the title (+0.5 pt), found by anyone, in separate messages or both in one (`guess.py`). Any other song titled « Artist - Title »: the artist (+0.5 pt, any artist of a featuring / duo counts) and the title (+0.5 pt), 1 pt in all; the title only (+1 pt) when the video title does not split them or in artist mode (`/blindtest artiste:`, the artist is known). XP and end-of-game coins follow the points (half for 0.5). Shows what was not found when the time is up. |
| `song.py` | `Song` (title, url, duration, kind, work, aliases, `artist_known`) and `song_parts`: the parts to find, their accepted answers and points (`artist_and_title`: 0.5 each). |
| `catalog.py` | Strict themes: a theme with « disney » uses only the Disney catalog (French version, or original if the theme says anglais / VO / english, or by default on an English server); a theme with « anime / manga / opening » uses only the anime catalog. Other themes go to the YouTube search. Also the theme suggestions of the autocomplete. |
| `recent.py` | Variety between games: catalog songs already played on the server (last 300, in memory) go after the ones not heard yet, oldest first (`fresh_first` in `start.py`, `remember` after each round). |
| `catalogs/*.json` | Hand-written lists, easy to extend: `disney.json` (film + French and English titles), `anime.json` (anime + opening + artist) and `cartoons.json` (French theme songs of cartoons, each with a hand-picked French video `url` played as is: only the cartoon is to find, +1 pt, word for word with one small typo per word allowed (`guess.matches`: « teen titans » is not « teen titans go »); theme words cartoon / dessin animé / générique / nickelodeon). Each entry becomes a YouTube search (`searchFr` / `searchEn` / `search` to override it), checked by `verify.py`. |
| `tracks.py` | Songs from a server playlist, or a theme searched on YouTube (« clip officiel », 1.5–8 min, no compilations / radios; SoundCloud if YouTube refuses the search). All songs come back shuffled: the extra ones are spares. Artist mode keeps only videos with the artist in the title (feat. included) or on their channel. Same song twice (clip, reupload) → kept once (`song_key`). |
| `lyrics_puzzle.py` | « Suite des paroles » mode (`/blindtest mode:`), like « N'oubliez pas les paroles »: from LRCLIB synced lyrics, picks 3 to 6 lines sung in a row after the intro (shown in full; enough for at least 8 s of singing before the cut, to have time to read) and the next line to find (every word of 3+ letters hidden as `` `_____` ``, max 8). The clip starts 2 s before the first line and stops 0.4 s before the line to find. The exact-line check (`compact`, `is_exact`: case, accents, punctuation and spaces ignored; backing vocals in brackets don't count) is in `answers.py`. |
| `lyrics_round.py` | One lyrics round: `prepare_lyrics` finds the lyrics (yt-dlp artist/track when known; the channel name only when the title has no artist) and skips songs without synced lyrics (`next_playable(prepare=…)`, up to 12 skips). « ✂️ Coupé ! » when the music stops, then 25 s to write the exact next line (wrong tries cost nothing); the first exact answer wins 1 point per hidden word; then the line is revealed with the title (without « (Paroles) »). A song is skipped when its duration differs from LRCLIB's by more than 2 s (another recording: the cut would fall at the wrong time). |
| `music_search.py` | Lyrics mode songs for a theme or an artist: YouTube Music « songs » search (official album audio, the version LRCLIB is timed on); falls back to the usual YouTube search (« paroles » videos) if YouTube Music fails or finds nothing. |
| `choices.py` | `/blindtest` autocomplete (server playlists, suggested themes) and the `mode` choices. |
| `clips.py` | `play_next`: plays the clip and checks after 2 s that it really started; if not, gets a fresh link once, then moves to the next song. `next_playable`: the next song whose audio stream YouTube gives (no "same title on SoundCloud" fallback: it often plays another song than the expected answer); the stream is checked with a small request before the round is announced; after 4 refusals in a row the game stops with a YOUTUBE_COOKIES hint. `clip_source`: the FFmpeg 15 s clip. |
| `verify.py` | Catalog songs: looks at 8 YouTube results and keeps the first whose title has the expected title (exact; for anime, a very close one if nothing exact; French title only for the French version) and no other catalog title (« Prince Ali » ≠ « Je suis ton meilleur ami »); covers, live, remixes, scenes, medleys refused. No safe video → next song. |
| `guess.py` | `found_parts`: what one message finds; the whole message, or each answer found inside it (« naruto blue bird », any order, small typos; short answers like « snk » must be exact). |
| `answers.py` | Answer check: no accents, case or punctuation, `(Official Video)` / `feat.` / artist removed, small typos accepted. |

### `cogs/webtoons/`
| File | What it does |
|---|---|
| `cog.py` | `WebtoonsCog`; on load, re-attaches the buttons to the existing message. |
| `constants.py` | Allowed statuses. |
| `autocomplete.py` | Suggests webtoon names and statuses. |
| `errors.py` | Error handler. |
| `message.py` | Updates the webtoon list message in its channel. |
| `commands/refresh.py` | `/webtoons` – refresh the message. |
| `commands/add_webtoon.py` · `update_webtoon.py` · `delete_webtoon.py` | `/add-webtoon`, `/update-webtoon`, `/delete-webtoon`. |
| `views/webtoon_view.py` | The ◀ ▶ page buttons (persistent – they keep working after a restart). |
| `views/pages.py` | Splits the list into pages, counts per status. |
| `views/embed.py` | The embed of one page. |

### `cogs/twitch/`
| File | What it does |
|---|---|
| `cog.py` | `TwitchCog`; starts the live checker and stops it on unload. |
| `autocomplete.py` | Suggests streamers. |
| `errors.py` | Error handler. |
| `commands/streamers.py` | `/streamers` – list. |
| `commands/add_streamer.py` · `update_streamer.py` · `delete_streamer.py` | `/add-streamer`, `/update-streamer`, `/delete-streamer`. |
| `tasks/watcher.py` | Loop every 2 minutes that checks all streamers. |
| `tasks/status.py` | Checks one streamer and detects "just went live". |
| `notifications/live.py` | Sends the "is live" message. |
| `notifications/embeds.py` | The live embed (title, game, thumbnail, button). |

### `cogs/music/` – the music player
How it works: `/play` searches YouTube (`ytdl.py`), puts the track in the server's queue
(`player/state.py`) and `player/` plays tracks one after the other. A message with buttons
(`views/player/`) is kept up to date. **DJ mode** (`dj/`) automatically adds similar
songs when the queue is empty.

| File | What it does |
|---|---|
| `__init__.py` | `setup` + re-exports `MusicCog`, `MusicTrack`, ... (used by the playlist cog). |
| `cog.py` | `MusicCog`: one music state per server (`get_state`). |
| `constants.py` | yt-dlp and FFmpeg options. |
| `models.py` | `MusicTrack`: title, url, duration, thumbnail, who asked. |
| `formatting.py` | `format_duration` (e.g. `3:45`). |
| `ytdl.py` | Search on YouTube + extract the track to play (`extract_stream`: yt-dlp's info, handed to `source.YtdlAudio`). A SoundCloud 30 s preview is replaced by a full version found by title, or refused (blind test: next song). |
| `soundcloud.py` | SoundCloud fallback when YouTube refuses: searches 5 results and keeps the first one playable in full. Go+ tracks only give a 30 s preview (format id `…_preview`) and DRM tracks fail: both are skipped. |
| `source.py` | Voice audio source: yt-dlp downloads the stream (`--load-info-json`, no second extraction; cookies, IPv4, chunked) and FFmpeg only encodes it from a pipe. Handing the googlevideo URL to FFmpeg directly got 403s. |
| `suggest.py` | `/play` autocomplete: YouTube results while typing (flat search, waits for a typing pause, cached 10 min). Picking one sends the video URL. |
| `youtube_title.py` | Video title via YouTube oEmbed (no bot check): a refused YouTube link is searched on SoundCloud by title. |
| `commands/play.py` | `/play recherche`, `/play radio:` or `/play artiste:` (artist autocomplete from Deezer). |
| `commands/radio.py` | `start_radio`: DJ mode on from an artist; his first song goes to the front of the queue and plays when the current one ends (never cut: ⏭ is there for that). `/play radio:` then follows the usual DJ rules (artist + close artists); `/play artiste:` locks the artist (`state.dj_artist`): only his songs and feats, until the DJ is turned off. The DJ button then shows « DJ : <artist> ». |
| `commands/voice.py` | Finds the user's voice channel and joins it. |
| `commands/controls.py` | `/pause`, `/resume`, `/skip`. |
| `commands/stop.py` | `/stop` – stop and clear the queue. |
| `commands/queue.py` | `/queue`. |
| `commands/leave.py` | `/leave`. |
| `commands/errors.py` | Error handler (wrong channel, ...). |
| `player/state.py` | `GuildMusicState` (queue, current track, DJ, ...) + `reset_state` (shared "stop everything"). |
| `player/playback.py` | `play_next` – the core loop: picks the next track and plays it. |
| `player/start.py` | Starts one track in the voice channel. |
| `player/after.py` | Called by Discord when a track ends → plays the next one. Logs why it ended: skip (`skip_requested`) or stream cut more than 10 s before the end. |
| `player/dj_queue.py` | Fills the queue with a DJ track when it's empty. |
| `player/message.py` | Updates the player message (in the music channel if one is set, else where /play was used). |
| `player/home.py` | Permanent player: one embed always in the music channel (idle when nothing plays), found again after a restart by scanning recent messages for `music:` buttons, kept after /leave. |
| `player/history.py` | `record_history`: notes each track that starts in voice (DJ picks included; a DB error never stops the music). Shown by the player's **Historique** button (`views/player/history.py`: private reply, 10 per page in `views/history.py`, last 100, open to everyone even outside voice). |
| `lyrics/lrclib.py` | Lyrics from LRCLIB (free, no key, cached 1 h): synced (LRC) when possible, the right artist (named before the dash or the channel) and a duration within 15 s of the playing track. |
| `lyrics/render.py` | Lyrics page: past lines small, the sung line big, the next ones, progress bar. |
| `lyrics/live.py` | Live page behind the player's **Paroles** button (`views/player/lyrics.py`, private, one per member, clicks within 3 s keep the open page, open outside voice): edited when each line starts (max 1 edit/s), follows the next tracks, stops after 14 min (Discord's 15 min limit). Position = Opus packets actually sent (`source.py`, 20 ms each, nothing counted while paused) minus `AUDIO_DELAY` (0.5 s: heard later than sent) plus the member's offset. |
| `lyrics/page.py` | Buttons on the lyrics page. **🎙️ Synchro**: clicked when the member hears a line start → snaps to the nearest line (minus 0.35 s of reaction) and measures his real delay; refused if no line within 6 s. ⏪ / ⏩: 0.5 s touch-ups. The offset is remembered per member. Also holds `AUDIO_DELAY` (default delay, 0.5 s). |
| `embeds/player.py` | The player embed (current track, queue, mode). |
| `embeds/track.py` | The "track added" embed. |
| `dj/recommendation.py` | Next DJ song: `picker.py` (Deezer), or a YouTube search kept only where the artist is named if Deezer is down. The reference (`dj_seed`) is the last song *someone asked for*, never a DJ pick, so it can't drift. |
| `dj/radio.py` | `/play radio:` / `artiste:`: the typed artist on Deezer (exact name first), one of his 10 most played songs as the first track and DJ reference; artist autocomplete (2.2 s max). |
| `dj/picker.py` | `pick_artist_track` (locked artist: his top tracks, feats included; when all were heard, replays avoiding only the last 5). Otherwise strict choice: ~60 % the reference artist's top tracks (feats included), ~40 % a top track of one of his 6 closest artists. Unknown artist → nothing (no random guess). |
| `dj/deezer.py` | Deezer public API (no key, cached 1 h): who sings a video (must be named before the dash or be the channel), top tracks, related artists. |
| `dj/matching.py` | Title/artist normalization: `song_key` ("KAARIS - VAN HALEN (Clip Officiel)" → "kaaris van halen"), whole-word artist matching, channel cleanup (VEVO, - Topic). |
| `dj/search.py` | YouTube search for the fallback above. |
| `dj/prefetch.py` | Prepares the next DJ song in advance so there's no silence. |
| `views/player/view.py` | `MusicPlayerView`: builds the button bar. |
| `views/player/checks.py` | You must be in the voice channel to click (except history, lyrics, playlist). |
| `views/player/playback.py` | ⏯ pause/resume and ⏭ skip buttons. |
| `views/player/stop.py` · `queue.py` · `leave.py` | Stop, show queue, leave buttons. |
| `views/player/shuffle.py` | Shuffle button (only in playlist mode). |
| `views/player/dj.py` | DJ mode on/off button. |
| `views/player/playlist.py` | ➕ Playlist: private menu (`views/playlist_pick.py`) to put the current song in one of your playlists, or « Nouvelle playlist… » (a window asks the name, then the song is added). No duplicate in a playlist. Works outside the voice channel. |

### `cogs/playlist/` – saved playlists (uses the music cog to play)
| File | What it does |
|---|---|
| `cog.py` | `PlaylistCog`, `get_music_cog()` to reach the music player. |
| `autocomplete.py` | Suggests your playlists / the server's playlists. |
| `youtube.py` | Reads a YouTube playlist link (for import). |
| `commands/create.py` · `rename.py` · `delete.py` | `/playlist-create`, `/playlist-rename`, `/playlist-delete`. |
| `commands/list.py` | `/playlists`. |
| `commands/show.py` | `/playlist-show`. |
| `commands/add.py` · `remove.py` | `/playlist-add`, `/playlist-remove`. |
| `commands/play.py` | `/playlist-play` – puts a playlist into the music queue. |
| `commands/play_helpers.py` | Joins voice, converts DB rows to `MusicTrack`s, starts playback. |
| `commands/import_playlist.py` | `/playlist-import` – imports a YouTube playlist. |
| `commands/import_helpers.py` | Saves the imported tracks and the result message. |

---

## 5. How to…

**Add a command to an existing cog** (e.g. gifs)
1. Create `cogs/gifs/slash/random_gif.py` with a class `RandomGifMixin` containing the `@app_commands.command`.
2. Add `RandomGifMixin` to the class list in `cogs/gifs/cog.py` (first position = registered last).

**Add a new cog**
1. Create `cogs/<name>/__init__.py` (with `async def setup(bot)`), `cog.py`, and your command files.
2. Add `"cogs.<name>"` to `EXTENSIONS` in `core/extensions.py`.

**Add a module (shown in `/setup`)**
1. Add an entry to `modules` in `shared/modules.json`: its cogs, the permissions it needs, and its channel label if it uses one. The bot's `/setup` and the website both pick it up.
2. Use `@channel_only("<key>")` on its commands and `bot.guild_settings.channel_for(guild_id, "<key>")` for messages it posts by itself.

**Add a database query**
1. Add a method to the right file in `database/repositories/` (or a new repository class inheriting `DatabaseConnection`).
2. If it's a new class, add it to the list in `database/database.py`.

### Pitfalls to know
- **Never name a sub-folder `commands/` and then use `commands.Bot` in that cog's `__init__.py`.**
  The folder replaces discord's `commands` module there. Use `from discord.ext.commands import Bot`
  (as in `cogs/music/__init__.py`), or name the folder `slash/`.
- Two mixins of the same cog must not have a method with the same name (one would silently replace the other).
- Keep files ≤ 100 lines: if a file gets close, move a function to a new file.
