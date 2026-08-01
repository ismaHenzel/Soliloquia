"""The parchment takes its colour from a property, not from the shader source."""

import tempfile
from pathlib import Path

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine

from diario.diary_store import DiaryStore
from diario.main import QML_DIR
from diario.preferences import Preferences
from diario.qmlmodule import provide

# A sheet on its own, with no diary around it. It lives in the qml directory
# while the test runs: that is how `Parchment` and `Theme` resolve at all --
# they are found by directory, not by import path.
SHEET = """
import QtQuick

Window {
    width: 400; height: 400; visible: true
    Parchment { anchors.fill: parent; paperColor: "#2040c0" }
}
"""


@pytest.fixture
def probe_sheet():
    sheet = QML_DIR / "ProbeSheet.qml"
    sheet.write_text(SHEET, encoding="utf-8")
    yield sheet
    sheet.unlink()


def test_the_paper_is_painted_in_the_colour_it_is_given(probe_sheet, qapp):
    scratch = Path(tempfile.mkdtemp())
    provide(DiaryStore, DiaryStore(data_file=scratch / "diary.enc"))
    provide(Preferences, Preferences(path=scratch / "preferences.json"))

    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(probe_sheet)))
    roots = engine.rootObjects()

    assert roots, "the probe sheet did not load -- does Parchment have paperColor?"

    grab = roots[0].grabWindow()
    middle = grab.pixelColor(grab.width() // 2, grab.height() // 2)

    assert middle.blue() > middle.red() + 40, (
        f"the sheet came out {middle.name()}: the shader is ignoring paperColor "
        f"-- is parchment.frag.qsb stale?"
    )
