export interface DiscordUser {
  id: string;
  username: string;
  global_name: string | null;
  avatar: string | null;
}

export interface PartialGuild {
  id: string;
  name: string;
  icon: string | null;
  owner?: boolean;
  permissions?: string;
  approximate_member_count?: number;
}

export interface Role {
  id: string;
  name: string;
  color: number;
  position: number;
  managed: boolean;
  permissions: string;
}

export interface Guild extends PartialGuild {
  owner_id: string;
  roles: Role[];
  approximate_member_count?: number;
}

export interface Channel {
  id: string;
  name: string;
  type: number;
  position: number;
  parent_id: string | null;
}

export interface Member {
  roles: string[];
  nick?: string | null;
  user?: DiscordUser & { bot?: boolean };
}
