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
from typing import Final

LIGHT: Final = "light"
NIGHT: Final = "night"
MODES: Final = (LIGHT, NIGHT)

Rgb = tuple[float, float, float]

# Not derived from anything, and deliberately: the desk is furniture of the
# room rather than of the scroll, and danger and absence do not follow taste.
DESK: Final = {LIGHT: "#241a10", NIGHT: "#0a0705"}

# The veil over the wave, with its opacity baked into the alpha channel so
# that `palette()` returns colours and nothing else.
DESK_TINT: Final = {LIGHT: "#591a1206", NIGHT: "#bf0a0a0a"}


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
        "danger": "#7a1f1f",
    }
