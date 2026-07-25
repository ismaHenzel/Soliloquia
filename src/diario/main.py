"""Application entry point."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths, QUrl
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterType
from PySide6.QtWidgets import QApplication, QMessageBox

# Absolute imports: under PyInstaller this file runs as a top-level script,
# where relative imports have no parent package.
from diario.diary_store import DiaryStore
from diario.highlight_marker import HighlightMarker

ASSETS_DIR = Path(__file__).parent / "assets"
QML_DIR = Path(__file__).parent / "qml"


def main() -> int:
    QApplication.setApplicationName("DiarioAntigo")
    QApplication.setOrganizationName("DiarioAntigo")
    app = QApplication(sys.argv)

    lock_dir = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.TempLocation)
    lock = QLockFile(str(Path(lock_dir) / "diario-antigo.lock"))
    if not lock.tryLock(0):
        message = "O Diário Antigo já está aberto em outra janela."
        sys.stderr.write(message + "\n")
        QMessageBox.warning(None, "Diário Antigo", message)
        return 1

    for font_file in ("Tangerine-Regular.ttf", "Tangerine-Bold.ttf"):
        QFontDatabase.addApplicationFont(str(ASSETS_DIR / font_file))

    store = DiaryStore()
    app.aboutToQuit.connect(store.finalize)

    qmlRegisterType(HighlightMarker, "Diario", 1, 0, "HighlightMarker")

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("store", store)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
