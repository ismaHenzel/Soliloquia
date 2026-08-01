"""The palette derivation, checked against the constants it replaces."""

import pytest

from diario.theme import LIGHT, NIGHT, palette

# Theme.qml as it stood before this feature. The derivation has to reproduce
# it: this is what stops a new theme from quietly changing the diary people
# already have.
TODAY = {
    "paper": "#d8c192",
    "ink": "#3a2418",
    "inkMuted": "#5e4726",
    "inkFaint": "#803a2418",
    "rollLine": "#663a2418",
    "roll": "#c2a163",
    "gold": "#c9a96b",
    "selection": "#805e4726",
    "handwriting": "#000000",
    "desk": "#241a10",
    "scrim": "#000000",
    "danger": "#7a1f1f",
    "fieldFill": "#30ffffff",
    "castShadow": "#33000000",
}

TOLERANCE = 3  # RGB points; the worst formula (roll) is off by 2


def channels(color):
    digits = color.lstrip("#")
    if len(digits) == 8:
        digits = digits[2:]
    return [int(digits[i : i + 2], 16) for i in (0, 2, 4)]


def gap(first, second):
    return max(
        abs(a - b) for a, b in zip(channels(first), channels(second), strict=True)
    )


@pytest.mark.parametrize("key,expected", sorted(TODAY.items()))
def test_the_default_light_palette_reproduces_todays_theme(key, expected):
    got = palette(LIGHT, "#d8c192", "#000000")[key]
    assert gap(got, expected) <= TOLERANCE, f"{key}: {got} vs {expected}"


def test_alpha_is_kept_on_the_colours_that_carry_it():
    light = palette(LIGHT, "#d8c192", "#000000")
    assert light["inkFaint"].startswith("#80")
    assert light["rollLine"].startswith("#66")
    assert light["selection"].startswith("#80")


def test_night_turns_the_furniture_light_against_a_dark_sheet():
    night = palette(NIGHT, "#141414", "#f0e6d2")
    assert channels(night["ink"])[0] > channels(night["paper"])[0] + 100


def test_the_pen_is_never_derived():
    """The letter is a choice, not a consequence of the paper."""
    for pen in ("#000000", "#1f2a44", "#f0e6d2"):
        assert palette(LIGHT, "#d8c192", pen)["handwriting"] == pen


def test_a_reddish_paper_does_not_wrap_the_hue_into_green():
    """The furniture is the paper shifted -19 degrees; near 0 that crosses zero."""
    ink = palette(LIGHT, "#e8c9c4", "#000000")["ink"]
    red, green, blue = channels(ink)
    assert red >= green and blue >= green
