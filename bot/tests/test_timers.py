"""/claim et /timers : textes et champs selon ce qui est disponible (sans base : délais simulés)."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from cogs.gacha.timers import GachaTimersCommand
from services.permissions.catalog import default_options


def run(command: str, timers: dict, economy: bool = True):
    sent = []

    async def member_timers(*_args):
        return timers

    async def language(_guild):
        return "fr"

    async def options(_guild, module):
        return {**default_options(module, "fr"), "godOsamodas": 0} if module != "gods" else {}

    async def is_enabled(_guild, module):
        return economy or module != "economy"

    async def god_of(*_args):
        return None

    async def send_message(*args, **kwargs):
        sent.append((args, kwargs))
    bot = SimpleNamespace(database=SimpleNamespace(member_timers=member_timers, get_god=god_of, god_of=god_of),
                          guild_settings=SimpleNamespace(language=language, options=options, is_enabled=is_enabled))
    cog = GachaTimersCommand()
    cog.bot = bot
    member = SimpleNamespace(id=1, mention="<@1>", display_name="Jotaro", display_avatar=None)
    interaction = SimpleNamespace(guild_id=1, user=member, response=SimpleNamespace(send_message=send_message))
    asyncio.run(getattr(GachaTimersCommand, command).callback(cog, interaction))
    return sent[0]


EMPTY = {"used": 0, "roll_reset": None, "next_claim": None, "next_daily": None, "next_spin": None, "tickets": 0,
         "spins": 0}


def test_claim_says_now_or_when():
    args, kwargs = run("claim", EMPTY)
    assert "maintenant" in args[0] and kwargs["ephemeral"]
    soon = datetime.now(timezone.utc) + timedelta(minutes=30)
    args, _ = run("claim", {**EMPTY, "next_claim": soon})
    assert f"<t:{int(soon.timestamp())}:R>" in args[0]


def test_timers_list_rolls_tickets_and_economy_only_when_enabled():
    soon = datetime.now(timezone.utc) + timedelta(minutes=30)
    _, kwargs = run("timers", {**EMPTY, "used": 2, "roll_reset": soon, "tickets": 3, "spins": 1})
    fields = {field.name: field.value for field in kwargs["embed"].fields}
    assert "3/5" in fields["🎲 Tirages /gacha"] and "rechargés" in fields["🎲 Tirages /gacha"]
    assert fields["🎟️ Lancers /gacha gratuits"] == "3" and "1 tour" in fields["🎡 /roue (tour gratuit)"]
    _, kwargs = run("timers", EMPTY, economy=False)
    names = [field.name for field in kwargs["embed"].fields]
    assert "📅 /daily" not in names and "5/5" in kwargs["embed"].fields[1].value
