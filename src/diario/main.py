"""Application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths, QUrl
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QMessageBox

# Importing these is what registers them into the `Diario` QML module -- the
# @QmlElement decorators run at import time, so HighlightMarker and
# ChapterFormatter must be imported even though nothing here references them
# by name.
from diario.chapter_format import ChapterFormatter  # noqa: F401
from diario.diary_store import DiaryStore
from diario.highlight_marker import HighlightMarker  # noqa: F401
from diario.preferences import Preferences
from diario.qmlmodule import provide

ASSETS_DIR = Path(__file__).parent / "assets"
QML_DIR = Path(__file__).parent / "qml"
FONT_FILES = ("Tangerine-Regular.ttf", "Tangerine-Bold.ttf")

ALREADY_OPEN_MESSAGE = "O Diário Antigo já está aberto em outra janela."


def _acquire_lock() -> QLockFile | None:
    """Return the held single-instance lock, or None if a copy already runs.

    The caller must keep the returned lock alive for the whole session: the
    lock file is released when the object is collected.
    """

    directory = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.TempLocation
    )
    lock = QLockFile(str(Path(directory) / "diario-antigo.lock"))

    return lock if lock.tryLock(0) else None


def _load_fonts() -> None:
    """Register the handwriting faces the parchment is written in."""

    for font_file in FONT_FILES:
        QFontDatabase.addApplicationFont(str(ASSETS_DIR / font_file))


def _report_already_open() -> None:
    """Say so on both channels: the terminal and, for a double-click, a dialog."""

    sys.stderr.write(ALREADY_OPEN_MESSAGE + "\n")
    QMessageBox.warning(None, "Diário Antigo", ALREADY_OPEN_MESSAGE)


def main() -> int:
    QApplication.setApplicationName("DiarioAntigo")
    app = QApplication(sys.argv)

    lock = _acquire_lock()  # stays bound: releasing it would let a second copy in
    if lock is None:
        _report_already_open()
        return 1

    _load_fonts()

    store = DiaryStore()
    app.aboutToQuit.connect(store.finalize)

    # QML reaches these as the `Diario` module's singletons. Handing the
    # instances over before the engine loads lets it adopt these rather than
    # default-constructing its own.
    provide(DiaryStore, store)
    provide(Preferences, Preferences())

    engine = QQmlApplicationEngine()
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        return 1

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
