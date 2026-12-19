import discord


def build_intents() -> discord.Intents:
    intents = discord.Intents.default()

    intents.guilds = True
    intents.members = True
    intents.message_content = True
    intents.voice_states = True
    intents.presences = True

    return intents