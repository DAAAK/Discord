from dataclasses import dataclass

import discord


@dataclass
class Purchase:
    """Un achat en cours : ce qu'il faut pour donner l'article."""

    bot: object
    interaction: discord.Interaction  # celui qui paie
    member: discord.Member  # celui qui reçoit (le même, sauf pour un cadeau)
    item: dict
    value: object  # couleur ou crime écrit par le membre
    language: str
    options: dict  # réglages de l'économie

    @property
    def guild_id(self) -> int:
        return self.member.guild.id
