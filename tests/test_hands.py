"""The bundled hands: they have to load, and to look the same size."""

import pytest
from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF

from diario.core.theme import DEFAULT_HAND, HANDS, hand_by_id
from diario.main import _load_fonts

REFERENCE_SIZE = 38  # the stored default


@pytest.fixture(scope="module", autouse=True)
def fonts(qapp):
    _load_fonts()


@pytest.mark.parametrize("hand", HANDS, ids=lambda hand: hand["id"])
def test_every_hand_actually_loads(hand):
    assert hand["family"] in QFontDatabase.families(), (
        f"{hand['file']} did not register as {hand['family']!r}"
    )


def x_height(hand):
    font = QFont(hand["family"])
    font.setBold(True)
    font.setPixelSize(round(REFERENCE_SIZE * hand["scale"]))

    return QFontMetricsF(font).xHeight()


@pytest.mark.parametrize("hand", HANDS, ids=lambda hand: hand["id"])
def test_the_hands_render_at_the_same_apparent_size(hand):
    """The scale is what stops the page from jumping when the hand changes."""
    ruler = x_height(hand_by_id(DEFAULT_HAND))
    assert abs(x_height(hand) - ruler) <= 0.6
