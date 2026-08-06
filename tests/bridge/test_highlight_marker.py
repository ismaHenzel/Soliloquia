from helpers.pixels import inked_pixels, opaque_colors
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QTextDocument

from diario.bridge.highlight_marker import (
    INK_COLOR,
    draw_underlines,
    underline_segments,
)


def _doc(text, width=None):
    doc = QTextDocument(text)
    if width is not None:
        doc.setTextWidth(width)
    doc.documentLayout().documentSize()  # force layout
    return doc


def test_no_ranges_means_no_underline(qapp):
    assert underline_segments(_doc("uma frase memorável"), []) == []


def test_empty_and_inverted_ranges_are_ignored(qapp):
    doc = _doc("uma frase memorável")
    assert underline_segments(doc, [[5, 5], [9, 3]]) == []


def test_single_line_highlight_produces_one_segment(qapp):
    segments = underline_segments(_doc("uma frase memorável"), [[4, 10]])
    assert len(segments) == 1
    x1, x2, baseline, height = segments[0]
    assert x2 > x1
    assert height > 0


def test_segment_starts_after_the_unhighlighted_prefix(qapp):
    doc = _doc("uma frase memorável")
    whole = underline_segments(doc, [[0, 19]])[0]
    tail = underline_segments(doc, [[4, 19]])[0]
    assert tail[0] > whole[0]  # starts further right
    assert tail[1] == whole[1]  # ends at the same place


def test_highlight_spanning_blocks_yields_a_segment_per_line(qapp):
    # "primeira" = 0..8, block 2 starts at 9
    segments = underline_segments(_doc("primeira\nsegunda"), [[6, 12]])
    assert len(segments) == 2
    assert segments[1][2] > segments[0][2]  # second line sits lower


def test_wrapped_line_yields_a_segment_per_visual_line(qapp):
    doc = _doc("palavra " * 30, width=120.0)
    segments = underline_segments(doc, [[0, 200]])
    assert len(segments) > 1
    baselines = [s[2] for s in segments]
    assert baselines == sorted(baselines)


def test_separate_ranges_produce_separate_segments(qapp):
    segments = underline_segments(_doc("uma frase memorável"), [[0, 3], [10, 19]])
    assert len(segments) == 2
    assert segments[0][1] <= segments[1][0]


def test_range_past_the_end_of_the_document_is_clipped(qapp):
    doc = _doc("curto")
    segments = underline_segments(doc, [[0, 9999]])
    assert len(segments) == 1
    assert segments[0][1] == underline_segments(doc, [[0, 5]])[0][1]


# ------------------------------------------------------------------ painting


def _painted(doc, ranges, size=(400, 120)):
    """Draw the underlines for `ranges` onto a transparent canvas."""
    image = QImage(size[0], size[1], QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)

    painter = QPainter(image)
    draw_underlines(painter, doc, ranges)
    painter.end()

    return image


def test_underline_actually_puts_ink_on_the_canvas(qapp):
    """Every non-pixel test passed while the feature was invisible on screen."""
    doc = _doc("uma frase memorável")
    assert inked_pixels(_painted(doc, [[4, 10]])) > 0


def test_nothing_is_painted_without_ranges(qapp):
    assert inked_pixels(_painted(_doc("uma frase memorável"), [])) == 0


def test_a_longer_highlight_paints_more_ink(qapp):
    doc = _doc("uma frase memorável")
    assert inked_pixels(_painted(doc, [[0, 19]])) > inked_pixels(
        _painted(doc, [[0, 5]])
    )


def test_the_underline_is_drawn_in_ink_colour(qapp):
    opaque = opaque_colors(_painted(_doc("uma frase memorável"), [[0, 19]]))
    assert opaque, "the underline left no solid pixels"

    # Premultiplied-alpha rounding moves a few channels by one step.
    ink = QColor(INK_COLOR)
    expected = (ink.red(), ink.green(), ink.blue())
    assert all(
        all(
            abs(channel - want) <= 2
            for channel, want in zip(rgb, expected, strict=True)
        )
        for rgb in opaque
    )


def _ink_top(image, x):
    """The highest row of column `x` carrying solid ink, or None if it is blank."""
    for y in range(image.height()):
        if image.pixelColor(x, y).alpha() > 200:
            return y
    return None


def test_the_underline_is_straight(qapp):
    """The mark is a plain rule: the ink must sit at one height throughout."""
    doc = _doc("uma frase bem mais longa para sublinhar de ponta a ponta")
    image = _painted(doc, [[0, 55]], size=(600, 120))

    tops = {_ink_top(image, x) for x in range(image.width())} - {None}

    assert tops, "the underline left no solid pixels"
    assert len(tops) == 1, f"the underline wobbles across rows {sorted(tops)}"
