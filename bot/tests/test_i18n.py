import json

from services.i18n import LOCALES_PATH, missing_keys, t
from services.i18n.commands import describe
from services.permissions import MODULES, default_options, module_label

CATALOG = json.loads((LOCALES_PATH.parents[1] / "shared" / "modules.json").read_text(encoding="utf-8"))


def test_every_key_exists_in_both_languages():
    assert missing_keys() == {}


def test_translation_with_values_and_fallback():
    assert t("en", "card.level", level=7) == "LEVEL 7"
    assert t("fr", "card.level", level=7) == "NIVEAU 7"
    assert t("de", "card.level", level=7) == "NIVEAU 7"  # langue inconnue : français
    assert t("en", "unknown.key") == "unknown.key"


def test_default_options_follow_language():
    assert default_options("welcome", "fr")["joinMessage"].startswith("Bienvenue")
    assert default_options("welcome", "en")["joinMessage"].startswith("Welcome")
    # Les réglages non traduits restent ceux du français
    assert default_options("xp", "en")["xpPerMessage"] == default_options("xp", "fr")["xpPerMessage"]


def test_every_module_has_an_english_label():
    english = CATALOG["localized"]["en"]["modules"]
    assert set(english) == set(MODULES)
    assert module_label(MODULES["music"], "en") == "Music"
    assert module_label(MODULES["music"], "fr") == "Musique"


def test_command_descriptions():
    assert describe("Lance un dé.", "en") == "Roll a die."
    assert describe("Lance un dé.", "fr") == "Lance un dé."
    assert describe("Texte inconnu", "en") == "Texte inconnu"
