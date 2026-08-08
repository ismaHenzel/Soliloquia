import os

import pytest

from diario.core import crypto

# Must be set before Qt is loaded, which is why the Qt imports below sit under
# this line rather than at the top of the file.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtQml import QQmlApplicationEngine

# Importing these registers them into the `Diario` QML module: the @QmlElement
# decorators run at import time, so HighlightMarker and ChapterFormatter have
# to be imported here even though the tests never name them.
from diario.bridge.chapter_formatter import ChapterFormatter  # noqa: F401
from diario.bridge.diary_store import DiaryStore
from diario.bridge.highlight_marker import HighlightMarker  # noqa: F401
from diario.bridge.preferences import Preferences
from diario.bridge.strings import Strings
from diario.main import QML_DIR, _load_fonts
from diario.qmlmodule import provide


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtGui import QGuiApplication

    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    """Production SCRYPT_N (2**15) costs ~100ms a derivation; tests don't need it."""
    monkeypatch.setattr(crypto, "SCRYPT_N", 2**8)


class _Ui:
    """Loads Main.qml and disposes of engines deterministically.

    The app only ever runs one engine; a test that leaves one alive lets its
    components and animations run during the next test's event loop.
    """

    def __init__(self):
        self._engines = []

    def load(self, store, prefs=None):
        """Points the QML singletons at this test's store before loading.

        `DiaryStore.create()` reads what `provide` stashed, so handing over the
        instance is what keeps each test on its own temp file instead of the
        real diary in the user's data directory.
        """
        provide(DiaryStore, store)
        preferences = prefs or Preferences(
            path=Path(tempfile.mkdtemp()) / "preferences.json"
        )
        provide(Preferences, preferences)
        provide(Strings, Strings(preferences))

        engine = QQmlApplicationEngine()
        engine.addImportPath(str(QML_DIR))
        engine.loadFromModule("Diario", "Main")
        roots = engine.rootObjects()
        assert roots, "Main.qml failed to load"
        self._engines.append(engine)
        return roots[0]

    def close_all(self):
        for engine in self._engines:
            engine.deleteLater()
        self._engines.clear()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QCoreApplication.processEvents()


@pytest.fixture(scope="session")
def hands(qapp):
    """The diary's hands, registered before anything measures a glyph.

    `main()` does this at startup and the tests did not, so every QML test was
    laid out in whatever Qt substitutes for a family it has never been given.
    There is no sign of it in the tree: `font.family` keeps reporting the name
    that was asked for, and only the metrics differ -- which cost a review
    round arguing about a panel that overflowed by 74 points in the substitute
    and fits with 1.8 to spare in Tangerine.

    Session-scoped, and after `qapp`: there has to be an application before a
    font can be registered, and registering the same file twice would hand Qt
    a second copy of a family it already has.
    """
    _load_fonts()


@pytest.fixture
def ui(qapp, hands):
    helper = _Ui()
    yield helper
    helper.close_all()
    # A leaked instance would silently become the next test's store.
    provide(DiaryStore, None)
    provide(Preferences, None)
    provide(Strings, None)
