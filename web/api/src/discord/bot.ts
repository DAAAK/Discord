import { config } from "../config.js";
import { cached, discord, forget } from "./rest.js";
import type { Channel, DiscordUser, Guild, Member, PartialGuild } from "./types.js";

const BOT = { bot: true } as const;

export const botUser = () => cached("bot:user", 3600, () => discord<DiscordUser>("/users/@me", BOT));

/** Propriétaires du bot : propriétaire de l'application (ou son équipe) + OWNER_IDS. */
export const ownerIds = () =>
  cached("bot:owners", 3600, async () => {
    const app = await discord<{ owner?: { id: string }; team?: { members: { user: { id: string } }[] } }>(
      "/oauth2/applications/@me",
      BOT,
    );
    const ids = app.team ? app.team.members.map((member) => member.user.id) : [app.owner?.id ?? ""];

    return new Set([...ids, ...config.extraOwnerIds].filter(Boolean));
  });

/** Tous les serveurs où le bot est installé (paginé par 200). */
export const botGuilds = () =>
  cached("bot:guilds", 30, async () => {
    const all: PartialGuild[] = [];
    let after = "0";

    for (;;) {
      const page = await discord<PartialGuild[]>(`/users/@me/guilds?limit=200&with_counts=true&after=${after}`, BOT);
      all.push(...page);

      if (page.length < 200) return all;
      after = page.at(-1)!.id;
    }
  });

export const guild = (id: string) =>
  cached(`guild:${id}`, 15, () => discord<Guild>(`/guilds/${id}?with_counts=true`, BOT));

export const guildChannels = (id: string) =>
  cached(`guild:${id}:channels`, 15, () => discord<Channel[]>(`/guilds/${id}/channels`, BOT));

export const botMember = async (guildId: string) =>
  cached(`guild:${guildId}:me`, 15, async () => {
    const me = await botUser();
    return discord<Member>(`/guilds/${guildId}/members/${me.id}`, BOT);
  });

/** Membres d'un serveur (1000 par page, 10 pages max), gardés 5 minutes. Nécessite l'intent « membres ». */
export const guildMembers = (id: string) =>
  cached(`guild:${id}:members`, 300, async () => {
    const all: Member[] = [];
    let after = "0";

    for (let page = 0; page < 10; page++) {
      const batch = await discord<Member[]>(`/guilds/${id}/members?limit=1000&after=${after}`, BOT);
      all.push(...batch);

      if (batch.length < 1000) break;
      after = batch.at(-1)!.user!.id;
    }

    return all;
  });

/** Le bot envoie un message (embed, boutons...) dans un salon. */
export const sendMessage = (channelId: string, body: object) =>
  discord<{ id: string }>(`/channels/${channelId}/messages`, BOT, { method: "POST", body: JSON.stringify(body) });

/** Le bot quitte le serveur. */
export async function leaveGuild(id: string): Promise<void> {
  await discord(`/users/@me/guilds/${id}`, BOT, { method: "DELETE" });
  forget("bot:guilds");
  forget(`guild:${id}`);
}
