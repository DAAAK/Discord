from services.images.fonts import FONTS_PATH, get_font
from services.images.glyphs import has_glyph, printable


def test_bundled_font_is_used():
    # Police du repo : le rendu ne dépend pas des polices installées sur le serveur
    assert (FONTS_PATH / "DejaVuSans.ttf").exists() and (FONTS_PATH / "DejaVuSans-Bold.ttf").exists()
    assert get_font(20).getname()[0] == "DejaVu Sans"


def test_accents_and_other_alphabets_are_kept():
    for text in ("Été à Noël, ça coûte 5 €", "Łukasz Żółw", "Владимир", "Ελένη", "Ægir ØÅ ñ ü"):
        assert printable(text) == text
        assert printable(text, bold=True) == text


def test_styled_letters_become_normal_and_missing_glyphs_are_removed():
    assert printable("𝓓𝓪𝓴") == "Dak"
    assert printable("Ｚｏｒｒｏ") == "Zorro"
    assert printable("Dak 🔥") == "Dak"
    assert not has_glyph("🔥")
