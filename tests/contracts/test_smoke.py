"""The package imports at all.

Worth its own test because the @QmlElement decorators run at import time: a
broken import here means the `Diario` QML module comes up empty and every
screen fails to load, which is exactly the failure PyInstaller builds hit.
"""


def test_the_qml_facing_types_import(qapp):
    from diario.bridge.diary_store import DiaryStore
    from diario.bridge.highlight_marker import HighlightMarker
    from diario.bridge.preferences import Preferences

    assert all((DiaryStore, HighlightMarker, Preferences))


def test_the_module_identity_is_declared_in_one_place():
    from diario import qmlmodule
    from diario.bridge import diary_store, highlight_marker, preferences

    modules = (diary_store, highlight_marker, preferences)

    assert all(m.QML_IMPORT_NAME == qmlmodule.QML_IMPORT_NAME for m in modules)
    assert all(
        m.QML_IMPORT_MAJOR_VERSION == qmlmodule.QML_IMPORT_MAJOR_VERSION
        for m in modules
    )
