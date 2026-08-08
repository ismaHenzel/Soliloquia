"""Application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QMessageBox

# Importing the five bridge types is what registers them into the `Diario` QML
# module -- the @QmlElement decorators run at import time, so HighlightMarker
# and ChapterFormatter must be imported even though nothing here references
# them by name. The two core imports below register nothing; they are sorted
# into the same block and are ordinary uses.
from diario.bridge.chapter_formatter import ChapterFormatter  # noqa: F401
from diario.bridge.diary_store import DiaryStore
from diario.bridge.highlight_marker import HighlightMarker  # noqa: F401
from diario.bridge.preferences import Preferences
from diario.bridge.strings import Strings
from diario.core import strings
from diario.core.theme import EXTRA_FONT_FILES, HANDS
from diario.qmlmodule import provide

ASSETS_DIR = Path(__file__).parent / "assets"
# The import path, not the directory the files sit in: the `Diario` module
# lives in the folder of that name just below.
QML_DIR = Path(__file__).parent / "qml"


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
    """Register every hand the diary can be written in.

    The list lives in `theme.py`, next to the scale each hand is measured at:
    a font file named in two places is a font file that will disagree with
    itself one day.
    """

    files = [hand["file"] for hand in HANDS] + list(EXTRA_FONT_FILES)
    for font_file in files:
        if QFontDatabase.addApplicationFont(str(ASSETS_DIR / font_file)) == -1:
            print(f"could not load the font {font_file}", file=sys.stderr)


def already_open_message(preferences: Preferences) -> str:
    """What a second copy is told, in the language of the first one's owner."""

    return strings.text_for(preferences.language)["alreadyOpen"]


def _report_already_open(preferences: Preferences) -> None:
    """Say so on both channels: the terminal and, for a double-click, a dialog."""

    message = already_open_message(preferences)
    sys.stderr.write(message + "\n")
    QMessageBox.warning(None, "Diário Antigo", message)


def main() -> int:
    QApplication.setApplicationName("DiarioAntigo")
    app = QApplication(sys.argv)

    # Before the lock, because the warning a second copy gets has to be in the
    # language the first one's owner chose. Reading a small JSON costs nothing.
    preferences = Preferences()

    lock = _acquire_lock()  # stays bound: releasing it would let a second copy in
    if lock is None:
        _report_already_open(preferences)
        return 1

    _load_fonts()

    store = DiaryStore()
    app.aboutToQuit.connect(store.finalize)

    # QML reaches these as the `Diario` module's singletons. Handing the
    # instances over before the engine loads lets it adopt these rather than
    # default-constructing its own.
    provide(DiaryStore, store)
    provide(Preferences, preferences)
    provide(Strings, Strings(preferences))

    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML_DIR))
    engine.loadFromModule("Diario", "Main")
    if not engine.rootObjects():
        return 1

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
