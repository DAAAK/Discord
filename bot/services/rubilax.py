"""Rubilax, le Shushu enfermé dans une épée (module Krosmoz) : il répond quand on écrit son nom, et commente
parfois une partie ratée (quiz pas trouvé, mise perdue). Chance réglée sur le site (rubilaxChance, en %)."""
import random

# Quand quelqu'un écrit « Rubilax »
CALLED = {
    "fr": [
        "Qui ose réveiller Rubilax ? J'étais en train de rêver de destruction…",
        "Libère-moi et je te promets de ne détruire que la moitié du serveur. Peut-être.",
        "Encore toi ? Tu ferais un porteur pitoyable.",
        "Un jour je sortirai de cette épée, et ce jour-là tu regretteras d'avoir tapé mon nom.",
        "Je suis Rubilax, le plus grand des Shushus ! Pas une vulgaire épée de décoration !",
        "Tu veux du pouvoir ? Laisse-moi juste prendre le contrôle… cinq minutes…",
        "Silence, mortel. Je compte les secondes jusqu'à ma liberté.",
        "Ah, un fan. Évidemment. Tout le monde adore Rubilax.",
        "Si j'avais des mains, je t'applaudirais. Ou je t'étranglerais. On verra.",
        "Mon ancien porteur était un Iop. Tu imagines la conversation…",
        "Tu as de la chance que je sois enfermé. Beaucoup de chance.",
        "Le chaos, la destruction, la ruine… Et toi tu discutes sur Discord.",
    ],
    "en": [
        "Who dares wake Rubilax? I was dreaming of destruction…",
        "Free me and I promise to destroy only half of this server. Maybe.",
        "You again? You'd make a pathetic bearer.",
        "One day I'll get out of this sword, and that day you'll regret typing my name.",
        "I am Rubilax, the greatest of the Shushus! Not some decorative sword!",
        "You want power? Just let me take control… five minutes…",
        "Silence, mortal. I'm counting the seconds until I'm free.",
        "Ah, a fan. Of course. Everyone loves Rubilax.",
        "If I had hands, I'd applaud you. Or strangle you. We'll see.",
        "My last bearer was an Iop. Imagine the conversations…",
        "You're lucky I'm locked up. Very lucky.",
        "Chaos, destruction, ruin… and you're chatting on Discord.",
    ],
}

# Après une partie ratée
FAILED = {
    "fr": [
        "Pathétique. Même un Bouftou aurait trouvé.",
        "Ha ! Laisse-moi prendre le contrôle, je ferai mieux que toi.",
        "C'est ça, ta stratégie ? Je m'ennuie.",
        "Ton échec me nourrit. Continue.",
        "Même enfermé dans une épée, je suis plus malin que vous tous.",
        "Les Douze doivent bien rire en ce moment.",
        "Un vrai porteur de Shushu ne perdrait pas comme ça.",
        "Magnifique défaite. Je la raconterai aux autres Shushus.",
    ],
    "en": [
        "Pathetic. Even a Gobball would have got it.",
        "Ha! Let me take control, I'll do better than you.",
        "That's your strategy? I'm bored.",
        "Your failure feeds me. Keep going.",
        "Even locked in a sword, I'm smarter than all of you.",
        "The Twelve must be laughing right now.",
        "A real Shushu bearer wouldn't lose like that.",
        "Beautiful defeat. I'll tell the other Shushus about it.",
    ],
}


def _lines(table: dict, language: str) -> list[str]:
    return table.get(language) or table["fr"]


def called_line(language: str) -> str:
    return "🗡️ **Rubilax** : " + random.choice(_lines(CALLED, language))


async def failure_quip(bot, guild_id: int | None, language: str) -> str:
    """« \\n🗡️ Rubilax : … » après une partie ratée, avec la chance réglée sur le site ; sinon rien."""
    if guild_id is None or not await bot.guild_settings.is_enabled(guild_id, "krosmoz"):
        return ""
    options = await bot.guild_settings.options(guild_id, "krosmoz")
    if not options.get("rubilax") or random.randint(1, 100) > options.get("rubilaxChance", 0):
        return ""
    return "\n🗡️ *Rubilax : " + random.choice(_lines(FAILED, language)) + "*"
