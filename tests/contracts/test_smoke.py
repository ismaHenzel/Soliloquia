"""The package imports at all.

Worth its own test because the @QmlElement decorators run at import time: a
broken import here means the `Diario` QML module comes up empty and every
screen fails to load, which is exactly the failure PyInstaller builds hit.
"""

import importlib
from pathlib import Path


def _bridge_module_names() -> list[str]:
    """Every module in `bridge/`, read off the folder rather than listed here.

    A hand-written list drifts from the folder the day a type is added, which
    is what happened to this file: it named three of five. `gen_qmltypes.py`
    scans for the same reason.
    """

    from diario import bridge

    folder = Path(bridge.__file__).parent

    return sorted(path.stem for path in folder.glob("*.py") if path.stem != "__init__")


def test_the_qml_facing_types_import(qapp):
    from PySide6.QtCore import QObject

    from diario.bridge.diary_store import DiaryStore
    from diario.bridge.highlight_marker import HighlightMarker
    from diario.bridge.preferences import Preferences

    types = (DiaryStore, HighlightMarker, Preferences)

    assert all(issubclass(qml_type, QObject) for qml_type in types)


def test_every_bridge_module_declares_the_same_module_identity():
    """One wrong `QML_IMPORT_NAME` and that type lands in a module nothing
    imports: no error, no warning, just a screen that comes up without it."""

    from diario import qmlmodule

    names = _bridge_module_names()

    assert len(names) >= 5, "the scan found no bridge modules to check"

    for name in names:
        module = importlib.import_module(f"diario.bridge.{name}")

        assert module.QML_IMPORT_NAME == qmlmodule.QML_IMPORT_NAME, name
        assert module.QML_IMPORT_MAJOR_VERSION == qmlmodule.QML_IMPORT_MAJOR_VERSION, (
            name
        )
