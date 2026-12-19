import { cached, discord } from "./rest.js";

export interface GuildMember {
  nick?: string | null;
  avatar?: string | null;
  user: { id: string; username: string; global_name?: string | null; avatar?: string | null; bot?: boolean };
}

const BOT = { bot: true } as const;

/** Un membre du serveur (erreur Discord 404 s'il n'en fait pas partie). */
export const guildMember = (guildId: string, userId: string) =>
  cached(`member:${guildId}:${userId}`, 300, () => discord<GuildMember>(`/guilds/${guildId}/members/${userId}`, BOT));

/** Tous les membres du serveur, sans les bots (par pages de 1 000 ; gardé 5 minutes). */
export const guildMembers = (guildId: string) =>
  cached(`members:${guildId}`, 300, async () => {
    const all: GuildMember[] = [];
    let after = "0";

    for (;;) {
      const page = await discord<GuildMember[]>(`/guilds/${guildId}/members?limit=1000&after=${after}`, BOT);
      all.push(...page);
      if (page.length < 1000) return all.filter((member) => !member.user.bot);
      after = page.at(-1)!.user.id;
    }
  });

export const memberName = (member: GuildMember) => member.nick ?? member.user.global_name ?? member.user.username;

export function memberAvatar(guildId: string, member: GuildMember): string {
  const id = member.user.id;
  if (member.avatar) return `https://cdn.discordapp.com/guilds/${guildId}/users/${id}/avatars/${member.avatar}.png?size=128`;
  if (member.user.avatar) return `https://cdn.discordapp.com/avatars/${id}/${member.user.avatar}.png?size=128`;
  return `https://cdn.discordapp.com/embed/avatars/${Number((BigInt(id) >> 22n) % 6n)}.png`;
}
