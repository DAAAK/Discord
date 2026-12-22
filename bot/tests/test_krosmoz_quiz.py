"""Devine le sort (Dofus / Wakfu) et le quiz perso Krosmoz : données et réponses acceptées."""
from collections import Counter

from cogs.blindtest.answers import normalize
from cogs.games.quiz.fuzzy import is_right
from cogs.games.quiz.krosmoz import CHARACTERS, answers
from cogs.games.spells.data import SPELLS, pick_spell


def test_spell_data_is_complete():
    assert len(SPELLS["dofus"]) > 800 and len(SPELLS["wakfu"]) > 300
    assert len(Counter(s.class_name("fr") for s in SPELLS["dofus"])) >= 19
    assert len(Counter(s.class_name("fr") for s in SPELLS["wakfu"])) == 18
    for spell in SPELLS["dofus"]:
        assert spell.names["fr"] and spell.description["fr"] and spell.answers("spell")
    assert all(spell.answers("class") for spell in SPELLS["wakfu"])


def test_spell_answers_and_hints():
    iop = next(s for s in SPELLS["dofus"] if s.class_name("fr") == "Iop" and "Iop" in s.description["fr"])
    assert is_right(iop.names["fr"], iop.answers("spell"))
    assert is_right("iop", iop.answers("class")) and not is_right("cra", iop.answers("class"))
    assert "Iop" not in iop.hint("fr", "class") and iop.names["fr"] not in iop.hint("fr", "spell")
    sacrier = next(s for s in SPELLS["wakfu"] if s.classes["en"] == "Sacrier")
    assert is_right("Sacrieur", sacrier.answers("class")) and is_right("sacrier", sacrier.answers("class"))
    assert sacrier.hint("fr", "class") is None  # Wakfu : pas de description, l'indice sera les lettres


def test_spells_do_not_repeat_soon():
    seen = [pick_spell(42, "wakfu").icon for _ in range(60)]
    assert len(set(seen)) == 60


def test_krosmoz_characters():
    names = [entry["name"] for entry in CHARACTERS]
    assert len(names) >= 50 and len(set(names)) == len(names)
    assert all(entry["wiki"] in ("en", "fr") and entry["page"] for entry in CHARACTERS)
    pin = next(entry for entry in CHARACTERS if entry["name"] == "Tristepin de Percedal")
    assert is_right("Tristepin", answers(pin)) and is_right("percedal", answers(pin))
    assert not is_right("yugo", answers(pin))
    assert normalize("Adamaï") in answers(next(e for e in CHARACTERS if e["name"] == "Adamaï"))


def test_every_krosmoz_character_has_its_picture():
    import asyncio
    from cogs.games.quiz.krosmoz import available, pick_krosmoz, reveal_files
    assert len(available()) == len(CHARACTERS)
    character, picture, accepted = asyncio.run(pick_krosmoz(99))
    assert picture.size[0] > 50 and accepted and character.image == "attachment://krosmoz.jpg"
    assert reveal_files(character, picture)[0].filename == "krosmoz.jpg"
