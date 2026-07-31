"""Identity of the `Diario` QML module, and the singleton injection hook.

Every class exposed to QML re-exports `QML_IMPORT_NAME` and
`QML_IMPORT_MAJOR_VERSION` from here: `pyside6-qmltyperegistrar` reads those
two names out of the module a `@QmlElement` class is defined in, so they have
to be importable there, but there should still be only one place that decides
what the module is called.

Those re-exports are also why every module in this package imports absolutely
(`from diario.x import y`) rather than relatively: `pyside6-metaobjectdump`,
which `tools/gen_qmltypes.py` runs over these files, cannot follow a bare
`from . import x`, and main.py runs as a top-level script under PyInstaller
where relative imports have no parent package at all.
"""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import QObject
from PySide6.QtQml import QQmlEngine

QML_IMPORT_NAME: Final = "Diario"
QML_IMPORT_MAJOR_VERSION: Final = 1
QML_IMPORT_MINOR_VERSION: Final = 0


def provide[T: QObject](cls: type[T], instance: T | None) -> None:
    """Choose the instance the engine will adopt as `cls`'s singleton.

    Call before loading the QML, and call again with `None` to clear it -- a
    leaked instance would silently become the next engine's singleton.
    """

    cls._qml_instance = instance


def provided[T: QObject](cls: type[T], *args: object, **kwargs: object) -> T:
    """The instance a `@QmlSingleton`'s `create()` should hand the engine.

    The engine default-constructs singletons, but both `main()` and the tests
    need to choose where the diary and the preferences are read from. They
    stash a configured instance with `provide` first; this returns it if
    present and builds a default one otherwise.

    Ownership stays on the Python side either way. Without this the engine
    would delete the store when it is torn down, and the tests -- which build a
    store, drive an engine with it and then keep asserting against it -- would
    be reading freed objects.
    """

    chosen = getattr(cls, "_qml_instance", None)
    instance = cls(*args, **kwargs) if chosen is None else chosen

    QQmlEngine.setObjectOwnership(instance, QQmlEngine.ObjectOwnership.CppOwnership)

    return instance
