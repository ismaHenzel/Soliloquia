"""The parchment takes its colour and its edges from properties, not from the
shader source."""

import tempfile
from pathlib import Path

import pytest
from helpers.pixels import opaque_colors
from PySide6.QtCore import QCoreApplication, QEvent, QUrl
from PySide6.QtQml import QQmlApplicationEngine

from diario.bridge.diary_store import DiaryStore
from diario.bridge.preferences import Preferences
from diario.main import QML_DIR
from diario.qmlmodule import provide

# A sheet on its own, with no diary around it. It is written to a scratch
# directory and reaches `Parchment` and `Theme` through `import Diario`, the
# same way every other file does.
#
# On a black desk, so a pixel the shader threw away reads as black rather than
# as whatever a Window paints when nobody says.
SHEET = """
import QtQuick
import Diario

Window {{
    width: 400; height: 400; visible: true
    color: "#000000"
    Parchment {{ anchors.fill: parent; paperColor: "#2040c0"; tornEdges: {torn} }}
}}
"""

MIDDLE = 200  # halfway down a 400-point sheet, clear of both rods


@pytest.fixture
def sheets(qapp):
    """Loads probe sheets, and takes both the file and the engines away after."""
    engines = []
    scratch = Path(tempfile.mkdtemp())
    path = scratch / "ProbeSheet.qml"
    provide(DiaryStore, DiaryStore(data_file=scratch / "diary.enc"))
    provide(Preferences, Preferences(path=scratch / "preferences.json"))

    def load(torn=True):
        path.write_text(SHEET.format(torn="true" if torn else "false"), "utf-8")
        engine = QQmlApplicationEngine()
        engine.addImportPath(str(QML_DIR))
        engine.load(QUrl.fromLocalFile(str(path)))
        engines.append(engine)
        roots = engine.rootObjects()

        assert roots, "the probe sheet did not load -- does Parchment have tornEdges?"

        return roots[0]

    yield load

    path.unlink(missing_ok=True)
    for engine in engines:
        engine.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    QCoreApplication.processEvents()
    provide(DiaryStore, None)
    provide(Preferences, None)


def _paper_pixels(window):
    """How many points of the grab are paper rather than desk."""

    return sum(
        1 for red, _, blue in opaque_colors(window.grabWindow()) if blue > red + 40
    )


def _is_paper(colour):
    """Blue enough to be the sheet: the desk is black and the ink is sepia."""
    return colour.blue() > colour.red() + 40


def test_the_paper_is_painted_in_the_colour_it_is_given(sheets):
    window = sheets()
    grab = window.grabWindow()
    middle = grab.pixelColor(grab.width() // 2, grab.height() // 2)

    assert middle.blue() > middle.red() + 40, (
        f"the sheet came out {middle.name()}: the shader is ignoring paperColor "
        f"-- is parchment.frag.qsb stale?"
    )


def test_a_torn_sheet_stops_short_of_its_own_side(sheets):
    """The tear is what the first column of the sheet is spent on."""
    grab = sheets(torn=True).grabWindow()

    assert not _is_paper(grab.pixelColor(0, MIDDLE)), (
        "the leftmost column is paper, so nothing was torn off it"
    )


def test_a_straight_sheet_is_paper_right_up_to_its_side(sheets):
    grab = sheets(torn=False).grabWindow()

    assert _is_paper(grab.pixelColor(0, MIDDLE)), (
        f"the leftmost column came out {grab.pixelColor(0, MIDDLE).name()}:"
        " the sheet is still being torn"
    )


def test_a_straight_sheet_is_the_larger_one(sheets):
    """Not only at one point: the tear runs the whole way down both sides."""
    torn = _paper_pixels(sheets(torn=True))
    straight = _paper_pixels(sheets(torn=False))

    assert straight > torn + 500, (
        f"straight covers {straight} points and torn {torn}: too close to be"
        " two different sheets"
    )
