"""The scroll's palette, derived from the two colours a person chooses.

`Theme.qml` used to be fifteen hand-written constants, and they were never
independent: the printed furniture -- rules, rods, the gold on the borders --
is the paper seen through varying amounts of ink. Deriving them is what makes
"black paper" a choice instead of a second palette to keep in sync, and it is
why night mode needs no colours of its own.

Two things are chosen, not one. `ink` and `handwriting` were always different
colours: the letter is pure black (the parchment shader warms it), while the
scroll's printed furniture is sepia. So the pen is chosen and the furniture is
derived from the paper -- dark on a light sheet, light on a dark one.

Nothing here imports Qt: the arithmetic is testable without a QApplication.
"""

from __future__ import annotations

import colorsys
from typing import Final, TypedDict

LIGHT: Final = "light"
NIGHT: Final = "night"
MODES: Final = (LIGHT, NIGHT)

Rgb = tuple[float, float, float]

# Not derived from anything, and deliberately: the desk is furniture of the
# room rather than of the scroll, and absence does not follow taste.
DESK: Final = {LIGHT: "#241a10", NIGHT: "#0a0705"}

# The veil over the wave, with its opacity baked into the alpha channel so
# that `palette()` returns colours and nothing else.
DESK_TINT: Final = {LIGHT: "#591a1206", NIGHT: "#bf0a0a0a"}

# How much red `danger` carries: the gap between the brightest and the dimmest
# channel of #7a1f1f, the red the diary has always refused a password in. This
# is the one part of the colour that is authored, because red is what "wrong"
# looks like on any paper -- the lightness is derived like everything else.
# Chroma rather than saturation, which is the same number only at one
# lightness: 0.746 saturation at a night value comes back a pale pink.
DANGER_CHROMA: Final = (0x7A - 0x1F) / 255


def _to_rgb(color: str) -> Rgb:
    """The rgb of `#rrggbb` or `#aarrggbb`, each channel in 0..1."""

    digits = color.lstrip("#")
    if len(digits) == 8:
        digits = digits[2:]

    red, green, blue = (int(digits[i : i + 2], 16) / 255 for i in (0, 2, 4))

    return red, green, blue


def _to_hex(rgb: Rgb, alpha: str = "") -> str:
    body = "".join(f"{round(min(1.0, max(0.0, c)) * 255):02x}" for c in rgb)

    return f"#{alpha}{body}"


def _shift(rgb: Rgb, *, value: float, hue: float = 0.0, sat: float = 1.0) -> Rgb:
    """`rgb` turned `hue` degrees, rescaled in saturation, set to `value`.

    In HSV because that is what makes "darker, same colour" one multiplication
    instead of three that drift apart.
    """

    old_hue, old_sat, _ = colorsys.rgb_to_hsv(*rgb)

    return colorsys.hsv_to_rgb(
        (old_hue + hue / 360) % 1.0, min(1.0, old_sat * sat), value
    )


def _mix(start: float, end: float, amount: float) -> float:
    return start + (end - start) * amount


def _danger(mode: str, value: float) -> Rgb:
    """The refusal red, at the lightness a sheet of `value` can be read against.

    Pure red at a fixed chroma, so the only thing the mode changes is how light
    it is: down towards the sheet's own shadow on a light page, and up towards
    white on a dark one -- 0.88 of the way, the same distance the ink takes.
    Authored as one colour for the light sheet it scored 1.62:1 on black paper,
    which is a message nobody can read.
    """

    lightness = _mix(value, 1.0, 0.88) if mode == NIGHT else value * 0.565
    saturation = min(1.0, DANGER_CHROMA / lightness) if lightness else 1.0

    return colorsys.hsv_to_rgb(0.0, saturation, lightness)


def palette(mode: str, paper: str, pen: str) -> dict[str, str]:
    """Every colour the scroll is drawn in, from the paper, the pen and the mode.

    The constants below were calibrated against the Theme.qml this replaces:
    at the light defaults they reproduce it within 2 RGB points.
    """

    sheet = _to_rgb(paper)
    _, _, value = colorsys.rgb_to_hsv(*sheet)

    if mode == NIGHT:
        # Away from the paper, towards white: on a dark sheet the printed
        # furniture has to be the light thing. Saturation is damped so that a
        # warm dark paper does not come back as a shouting orange.
        ink = _shift(sheet, sat=0.55, value=_mix(value, 1.0, 0.88))
    else:
        ink = _shift(sheet, hue=-19, sat=1.81, value=value * 0.268)

    _, _, ink_value = colorsys.rgb_to_hsv(*ink)

    # Turned back towards the paper's hue rather than mixed with it: mixing two
    # hues takes the long way round the wheel whenever one of them crosses zero.
    muted = _shift(
        ink,
        hue=14.25 if mode == LIGHT else 0.0,
        value=_mix(ink_value, value, 0.229),
    )

    return {
        "paper": _to_hex(sheet),
        "handwriting": _to_hex(_to_rgb(pen)),
        "ink": _to_hex(ink),
        "inkMuted": _to_hex(muted),
        "inkFaint": _to_hex(ink, alpha="80"),
        "rollLine": _to_hex(ink, alpha="66"),
        # The rods are the same sheet, wound: the paper carried a seventh of
        # the way towards the ink, and a little more saturated for the coil.
        "roll": _to_hex(_shift(sheet, sat=1.51, value=_mix(value, ink_value, 0.139))),
        "gold": _to_hex(_shift(sheet, sat=1.44, value=_mix(value, ink_value, 0.095))),
        "selection": _to_hex(muted, alpha="80"),
        "desk": DESK[mode],
        "deskTint": DESK_TINT[mode],
        "fieldFill": "#30ffffff",
        "castShadow": "#33000000",
        "scrim": "#000000",
        "danger": _to_hex(_danger(mode, value)),
    }


DEFAULT_FONT_SIZE: Final = 38
MIN_FONT_SIZE: Final = 16
MAX_FONT_SIZE: Final = 72
FONT_SIZE_STEP: Final = 2

# What the menu shows over what the disk keeps. Calibrated by measurement:
# Tangerine bold has an x-height of 0.2559 of its pixel size, the interface
# font 0.5359, and a point is 4/3 of a pixel at 96 DPI -- which puts the ratio
# at 0.358. 14/38 sits within 3% of that *and* makes today's default exact in
# both directions, which no round decimal does.
APPARENT_PER_STORED: Final = 14 / 38

MIN_APPARENT_SIZE: Final = round(MIN_FONT_SIZE * APPARENT_PER_STORED)  # 6
MAX_APPARENT_SIZE: Final = round(MAX_FONT_SIZE * APPARENT_PER_STORED)  # 27


def clamp_font_size(size: int) -> int:
    """Return `size` pulled back inside the range the UI offers."""

    return max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, size))


def stored_to_apparent(size: int) -> int:
    """The number the menu shows for a size the disk keeps."""

    return round(clamp_font_size(size) * APPARENT_PER_STORED)


def apparent_to_stored(size: int) -> int:
    """The size to keep for a number someone typed in the menu."""

    return clamp_font_size(round(size / APPARENT_PER_STORED))


# Whether the sheet is torn down its sides or cut straight. Torn by default:
# it is the diary the app has always opened on, and a preference that changes
# how the diary looks on an upgrade is a preference nobody asked for.
DEFAULT_TORN_EDGES: Final = True


class Hand(TypedDict):
    id: str
    name: str
    family: str
    file: str
    scale: float


# The scales are measured, not guessed: each is the ratio between Tangerine's
# x-height and the hand's own, in bold at the same pixel size. It is what makes
# the four render at the same apparent size, so changing hands does not make
# the page jump. Note the family Qt reports for IM Fell: FELL in capitals.
HANDS: Final[tuple[Hand, ...]] = (
    {
        "id": "tangerine",
        "name": "Tangerine",
        "family": "Tangerine",
        "file": "Tangerine-Bold.ttf",
        "scale": 1.0,
    },
    {
        "id": "fell",
        "name": "IM Fell English",
        "family": "IM FELL English",
        "file": "IMFeENrm28P.ttf",
        "scale": 0.546,
    },
    {
        "id": "garamond",
        "name": "EB Garamond",
        "family": "EB Garamond",
        "file": "EBGaramond[wght].ttf",
        "scale": 0.640,
    },
    {
        "id": "caveat",
        "name": "Caveat",
        "family": "Caveat",
        "file": "Caveat[wght].ttf",
        "scale": 0.640,
    },
)

DEFAULT_HAND: Final = "tangerine"

# Tangerine ships a regular face too; it is loaded but never named, because
# `Theme.handwritingFont` asks for bold.
EXTRA_FONT_FILES: Final = ("Tangerine-Regular.ttf",)


_HANDS_BY_ID: Final = {hand["id"]: hand for hand in HANDS}


def hand_by_id(hand_id: str) -> Hand:
    """The hand with this id, or the default -- a hand that left the project
    must not take the diary's lettering down with it."""

    return _HANDS_BY_ID.get(hand_id, _HANDS_BY_ID[DEFAULT_HAND])


# Five wells each. The first of every row is that mode's default, which is what
# makes a swatch the way back from any colour someone regrets.
SWATCHES: Final = {
    LIGHT: {
        "pen": ("#000000", "#3a2418", "#1f2a44", "#6b2a1f", "#2f3d22"),
        "paper": ("#d8c192", "#e8ddc4", "#cbb488", "#dcc3b0", "#c8cbb0"),
    },
    NIGHT: {
        "pen": ("#f0e6d2", "#ffffff", "#e8c07a", "#cfe0f0", "#c9c9c9"),
        # The first is what night opens on: tanned leather rather than a grey
        # slab, which is the sheet the light mode's parchment ages into. It
        # takes the place of the near-identical #241a10 that used to sit here.
        "paper": ("#302414", "#141414", "#101823", "#1e1e1e", "#0a0a0a"),
    },
}


def defaults_for(mode: str) -> dict[str, str]:
    """The paper and pen a mode starts from."""

    wells = SWATCHES.get(mode, SWATCHES[LIGHT])

    return {"paper": wells["paper"][0], "pen": wells["pen"][0]}


def parse_color(text: str) -> str | None:
    """`#rrggbb` from what someone typed, or None if it is not one yet.

    Deliberately strict about length: half a colour is what a field looks like
    mid-keystroke, and repainting the page on every letter would make the diary
    flicker while someone types.
    """

    digits = text.strip().lstrip("#").lower()
    if len(digits) != 6 or any(c not in "0123456789abcdef" for c in digits):
        return None

    return f"#{digits}"
