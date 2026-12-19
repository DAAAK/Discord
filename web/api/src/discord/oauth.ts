import { config } from "../config.js";
import { discord } from "./rest.js";
import type { DiscordUser, PartialGuild } from "./types.js";

export function authorizeUrl(state: string): string {
  const params = new URLSearchParams({
    client_id: config.clientId,
    redirect_uri: config.redirectUri,
    response_type: "code",
    scope: "identify guilds",
    state,
    prompt: "none",
  });

  return `https://discord.com/oauth2/authorize?${params}`;
}

export async function exchangeCode(code: string): Promise<string> {
  const response = await fetch("https://discord.com/api/v10/oauth2/token", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: config.clientId,
      client_secret: config.clientSecret,
      grant_type: "authorization_code",
      code,
      redirect_uri: config.redirectUri,
    }),
  });

  if (!response.ok) {
    throw new Error(`Échange du code OAuth refusé (${response.status})`);
  }

  const { access_token } = (await response.json()) as { access_token: string };

  return access_token;
}

export const fetchUser = (token: string) => discord<DiscordUser>("/users/@me", { bearer: token });

export const fetchUserGuilds = (token: string) =>
  discord<PartialGuild[]>("/users/@me/guilds", { bearer: token });
