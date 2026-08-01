import os

import pytest

from diario import crypto

# Must be set before Qt is loaded, which is why the Qt imports below sit under
# this line rather than at the top of the file.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, QUrl
from PySide6.QtQml import QQmlApplicationEngine

# Importing these registers them into the `Diario` QML module: the @QmlElement
# decorators run at import time, so HighlightMarker and ChapterFormatter have
# to be imported here even though the tests never name them.
from diario.chapter_format import ChapterFormatter  # noqa: F401
from diario.diary_store import DiaryStore
from diario.highlight_marker import HighlightMarker  # noqa: F401
from diario.main import QML_DIR
from diario.preferences import Preferences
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
        provide(
            Preferences,
            prefs or Preferences(path=Path(tempfile.mkdtemp()) / "preferences.json"),
        )

        engine = QQmlApplicationEngine()
        engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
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


@pytest.fixture
def ui(qapp):
    helper = _Ui()
    yield helper
    helper.close_all()
    # A leaked instance would silently become the next test's store.
    provide(DiaryStore, None)
    provide(Preferences, None)
