import discord


def fill_template(text: str, member: discord.Member | discord.User, guild: discord.Guild, **extra) -> str:
    """Remplace {user}, {name}, {server}, {count}, {level}... dans un message choisi par un admin.

    Simple remplacement de texte (pas str.format) : un message mal écrit ne peut pas planter le bot.
    """
    values = {
        "{user}": member.mention,
        "{name}": member.display_name,
        "{server}": guild.name,
        "{count}": str(guild.member_count or len(guild.members)),
        **{f"{{{key}}}": str(value) for key, value in extra.items()},
    }

    for placeholder, value in values.items():
        text = text.replace(placeholder, value)

    return text[:2000]
