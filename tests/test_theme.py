"""The palette derivation, checked against the constants it replaces."""

import pytest

from diario.core.theme import (
    DEFAULT_HAND,
    HANDS,
    LIGHT,
    MAX_APPARENT_SIZE,
    MAX_FONT_SIZE,
    MIN_APPARENT_SIZE,
    MIN_FONT_SIZE,
    NIGHT,
    SWATCHES,
    apparent_to_stored,
    defaults_for,
    hand_by_id,
    palette,
    parse_color,
    stored_to_apparent,
)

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


def luminance(color):
    """WCAG relative luminance: the channels linearised and weighted by eye."""
    linear = [
        c / 3294.6 if c <= 10.3 else ((c / 255 + 0.055) / 1.055) ** 2.4
        for c in channels(color)
    ]
    return sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), linear, strict=True))


def contrast(first, second):
    """The WCAG ratio between two colours, 1:1 to 21:1."""
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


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


# WCAG AA for body text. `danger` letters one thing -- the refusal under the
# password field -- and it is the only word that says which refusal it was.
MIN_DANGER_CONTRAST = 4.5

WELLS = [
    (mode, paper, pen)
    for mode, wells in SWATCHES.items()
    for paper in wells["paper"]
    for pen in wells["pen"]
]


@pytest.mark.parametrize("mode,paper,pen", WELLS)
def test_the_refusal_red_can_be_read_on_every_paper_offered(mode, paper, pen):
    """The guard on the one colour that is authored rather than derived.

    Held at its light-sheet value it scored 1.62:1 on the night wells, which
    left a wrong password with nothing but the shake to say so. Measured worst
    case now: 5.57:1 in daylight, 6.54:1 at night.
    """
    colors = palette(mode, paper, pen)
    ratio = contrast(colors["danger"], colors["paper"])

    assert ratio >= MIN_DANGER_CONTRAST, (
        f"{mode} {paper}: {colors['danger']} reads at only {ratio:.2f}:1"
    )


def test_a_reddish_paper_does_not_wrap_the_hue_into_green():
    """The furniture is the paper shifted -19 degrees; near 0 that crosses zero."""
    ink = palette(LIGHT, "#e8c9c4", "#000000")["ink"]
    red, green, blue = channels(ink)
    assert red >= green and blue >= green


def test_todays_default_size_is_exact_in_both_directions():
    """38 stored is 14 in the menu, and 14 typed is 38 again."""
    assert stored_to_apparent(38) == 14
    assert apparent_to_stored(14) == 38


@pytest.mark.parametrize("apparent", range(MIN_APPARENT_SIZE, MAX_APPARENT_SIZE + 1))
def test_the_menu_scale_round_trips(apparent):
    assert stored_to_apparent(apparent_to_stored(apparent)) == apparent


def test_the_menu_scale_is_monotonic():
    sizes = [stored_to_apparent(s) for s in range(MIN_FONT_SIZE, MAX_FONT_SIZE + 1)]
    assert sizes == sorted(sizes)
    assert sizes[0] == MIN_APPARENT_SIZE
    assert sizes[-1] == MAX_APPARENT_SIZE


@pytest.mark.parametrize(
    "apparent,expected", [(0, MIN_FONT_SIZE), (999, MAX_FONT_SIZE)]
)
def test_a_size_out_of_range_is_clamped(apparent, expected):
    assert apparent_to_stored(apparent) == expected


def test_tangerine_is_the_ruler_the_other_hands_are_measured_against():
    assert hand_by_id(DEFAULT_HAND)["scale"] == 1.0
    assert all(0.4 <= hand["scale"] <= 1.0 for hand in HANDS)


def test_an_unknown_hand_falls_back_to_the_default():
    assert hand_by_id("no-such-hand")["id"] == DEFAULT_HAND


@pytest.mark.parametrize(
    "text,expected",
    [
        ("#d8c192", "#d8c192"),
        ("#D8C192", "#d8c192"),
        ("d8c192", "#d8c192"),
        ("  #d8c192  ", "#d8c192"),
        ("#d8c19", None),
        ("#d8c1922", None),
        ("#gggggg", None),
        ("", None),
        ("azul", None),
    ],
)
def test_parse_color(text, expected):
    assert parse_color(text) == expected


def test_every_mode_offers_its_defaults_as_the_first_swatch():
    for mode, wells in SWATCHES.items():
        defaults = defaults_for(mode)
        assert wells["pen"][0] == defaults["pen"]
        assert wells["paper"][0] == defaults["paper"]


def test_the_light_defaults_are_todays_diary():
    assert defaults_for(LIGHT) == {"paper": "#d8c192", "pen": "#000000"}


def test_the_night_paper_is_the_warm_dark_one():
    """Night opens on tanned leather, not on a grey slab."""
    assert defaults_for(NIGHT)["paper"] == "#302414"
