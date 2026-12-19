import discord

from services.permissions import MODULES, PERMISSIONS

from .session import SessionView


def _needs(module) -> str:
    if not module.permissions:
        return "Aucune permission en plus"

    return "Demande : " + ", ".join(PERMISSIONS[name][0] for name in module.permissions)


class ModulesView(SessionView):
    """Étape 1/3 : choix des modules."""

    def __init__(self, session):
        super().__init__(session)

        options = [
            discord.SelectOption(
                label=module.label,
                value=module.key,
                emoji=module.emoji,
                description=f"{module.description} · {_needs(module)}"[:100],
                default=module.key in session.modules,
            )
            for module in MODULES.values()
        ]

        select = discord.ui.Select(
            placeholder="Choisis les modules à activer",
            min_values=0,
            max_values=len(options),
            options=options,
            row=0,
        )
        select.callback = self.on_select
        self.select = select
        self.add_item(select)

    def render(self) -> dict:
        return {
            "content": (
                "**Étape 1/3 — Modules**\n"
                "Choisis les fonctionnalités à activer. Les permissions dont chaque "
                "module a besoin sont indiquées sous son nom."
            ),
            "embed": None,
        }

    async def on_select(self, interaction: discord.Interaction) -> None:
        # Garde l'ordre du catalogue, peu importe l'ordre des clics.
        chosen = set(self.select.values)
        self.session.modules = [key for key in MODULES if key in chosen]

        for option in self.select.options:
            option.default = option.value in chosen

        await interaction.response.defer()

    @discord.ui.button(label="Suivant", emoji="▶️", style=discord.ButtonStyle.primary, row=1)
    async def next_step(self, interaction: discord.Interaction, _button) -> None:
        from .channels import first_channel_view

        await self.go_to(interaction, first_channel_view(self.session))
