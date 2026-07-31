"""Pixel-level helpers for the tests that check something is actually drawn.

Every non-pixel test passed while the highlight feature was invisible on
screen -- so a few tests have to look at pixels.
Doing that through `QImage.pixelColor` costs one Python call per pixel, about
600k per comparison at window size; these read the raw buffer instead.

Every function converts to ARGB32 first, where one pixel is exactly one native
32-bit word (0xAARRGGBB) and rows carry no padding. The converted image is kept
in a local for as long as the memoryview over it is alive -- dropping it would
leave the view pointing at freed memory.
"""

from __future__ import annotations

from PySide6.QtGui import QImage

_ARGB32 = QImage.Format.Format_ARGB32
_OPAQUE_ALPHA = 200


def _words(image: QImage) -> memoryview:
    """The image's pixels, one 32-bit word each."""

    return memoryview(image.constBits()).cast("I")


def changed_pixels(before: QImage, after: QImage) -> int:
    """How many pixels differ between two grabs of the same surface."""

    old, new = before.convertToFormat(_ARGB32), after.convertToFormat(_ARGB32)
    if old.size() != new.size():
        raise ValueError(f"grabs differ in size: {old.size()} vs {new.size()}")

    pairs = zip(_words(old), _words(new), strict=True)

    return sum(1 for a, b in pairs if a != b)


def inked_pixels(image: QImage) -> int:
    """How many pixels carry any ink at all, over a transparent canvas."""

    argb = image.convertToFormat(_ARGB32)

    return sum(1 for word in _words(argb) if word >> 24 > 0)


def opaque_colors(image: QImage) -> list[tuple[int, int, int]]:
    """The (r, g, b) of every pixel solid enough to judge the ink colour by."""

    argb = image.convertToFormat(_ARGB32)

    return [
        ((word >> 16) & 0xFF, (word >> 8) & 0xFF, word & 0xFF)
        for word in _words(argb)
        if word >> 24 > _OPAQUE_ALPHA
    ]
