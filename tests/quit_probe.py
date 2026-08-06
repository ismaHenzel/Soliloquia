"""A whole application, launched so that its own scroll can close it.

Qt's quit tears down more than one process can put back: after a real
`exec()` returns, the next window's first frame comes out wrong, which
silently breaks the pixel tests further down the suite. So the one test that
lets the application actually leave runs here, as a child process, and its
exit code is the assertion.

Never points at the reader's diary: it makes its own in a temporary directory.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QMetaObject, QTimer  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402

from diario.bridge.diary_store import DiaryStore  # noqa: E402
from diario.bridge.highlight_marker import HighlightMarker  # noqa: F401,E402
from diario.bridge.preferences import Preferences  # noqa: E402
from diario.core import crypto  # noqa: E402
from diario.main import QML_DIR, _load_fonts  # noqa: E402
from diario.qmlmodule import provide  # noqa: E402

TAP_AT_MS = 900  # after the scroll has finished unrolling
WATCHDOG_MS = 8000  # roll, pause and veil together are under 1200ms
NEVER_QUIT = 2


def _password_scroll_grip(window):
    """The button over one of the password scroll's two rods."""

    screen = next(
        child
        for child in window.findChildren(object)
        if child.metaObject().indexOfProperty("registering") >= 0
    )

    return next(
        child
        for child in screen.findChildren(object)
        if "RollerGrip" in child.metaObject().className()
    )


def _sealed_diary(directory: Path) -> Path:
    """A diary on disk, so the app comes up asking for the password."""

    path = directory / "diary.enc"
    setup = DiaryStore(data_file=path)
    setup.createPassword("segredo")
    setup.finalize()

    return path


def main() -> int:
    crypto.SCRYPT_N = 2**8  # the real cost buys nothing here
    app = QGuiApplication([])
    _load_fonts()

    workspace = Path(tempfile.mkdtemp())
    provide(DiaryStore, DiaryStore(data_file=_sealed_diary(workspace)))
    provide(Preferences, Preferences(path=workspace / "preferences.json"))

    engine = QQmlApplicationEngine()
    engine.addImportPath(str(QML_DIR))
    engine.loadFromModule("Diario", "Main")
    roots = engine.rootObjects()
    if not roots:
        print("Main.qml failed to load", file=sys.stderr)
        return 1

    grip = _password_scroll_grip(roots[0])
    QTimer.singleShot(TAP_AT_MS, lambda: QMetaObject.invokeMethod(grip, "activated"))

    stalled: list[str] = []
    watchdog = QTimer()
    watchdog.setSingleShot(True)
    watchdog.timeout.connect(lambda: (stalled.append("x"), app.quit()))
    watchdog.start(WATCHDOG_MS)

    code = app.exec()

    if stalled:
        print("the scroll rolled shut but the application stayed open", file=sys.stderr)
        return NEVER_QUIT

    return code


if __name__ == "__main__":
    raise SystemExit(main())
