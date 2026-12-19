import type { ContentKind } from "./db/content.js";

// Doit correspondre à bot/cogs/webtoons/constants.py
export const WEBTOON_STATUSES = ["To Read", "On Going", "Up to Date", "Done"];

function text(body: Record<string, unknown>, name: string, max: number): string | null {
  const value = typeof body[name] === "string" ? (body[name] as string).trim() : "";
  return value && value.length <= max ? value : null;
}

/** Valide les champs : erreur (texte) ou valeurs propres. `partial` : modification, la clé ne change pas. */
export const CONTENT_KINDS: Record<string, ContentKind> = {
  gifs: {
    table: "Gifs",
    key: { column: "Name", name: "name" },
    fields: [{ column: "Url", name: "url" }],
    validate(body, partial) {
      const name = text(body, "name", 100);
      const url = text(body, "url", 500);
      if (!partial && !name) return "Nom manquant";
      if (!url || !(url.startsWith("http://") || url.startsWith("https://"))) {
        return "L'URL doit commencer par http:// ou https://";
      }
      return { name: name ?? "", url };
    },
  },
  webtoons: {
    table: "Webtoons",
    key: { column: "Name", name: "name" },
    fields: [
      { column: "Chapter", name: "chapter" },
      { column: "Status", name: "status" },
    ],
    refreshBot: true,
    validate(body, partial) {
      const name = text(body, "name", 200);
      const chapter = Number(body.chapter);
      const status = String(body.status ?? "");
      if (!partial && !name) return "Nom manquant";
      if (!Number.isInteger(chapter) || chapter < 0 || chapter > 100000) return "Chapitre invalide";
      if (!WEBTOON_STATUSES.includes(status)) return `Statut invalide (${WEBTOON_STATUSES.join(", ")})`;
      return { name: name ?? "", chapter, status };
    },
  },
  help: {
    table: "Commands",
    key: { column: "Name", name: "name" },
    fields: [{ column: "Description", name: "description" }],
    refreshBot: true,
    validate(body, partial) {
      const raw = text(body, "name", 100);
      const name = raw && raw.startsWith("/") ? raw.slice(1) : raw;
      const description = text(body, "description", 1000);
      if (!partial && !name) return "Nom manquant";
      if (!description) return "Description manquante";
      return { name: name ?? "", description };
    },
  },
  streamers: {
    table: "Streamers",
    key: { column: "DiscordUserId", name: "userId", bigint: true },
    fields: [{ column: "TwitchUsername", name: "twitchUsername" }],
    insertDefaults: { LastLiveStatus: 0 },
    validate(body, partial) {
      const userId = text(body, "userId", 20) ?? "";
      const twitch = text(body, "twitchUsername", 25)?.toLowerCase() ?? "";
      if (!partial && !/^\d{17,20}$/.test(userId)) return "ID Discord du membre invalide";
      if (!/^[a-z0-9_]{3,25}$/.test(twitch)) return "Pseudo Twitch invalide";
      return { userId, twitchUsername: twitch };
    },
  },
};
