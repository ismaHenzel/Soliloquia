"""What the diary says, handed to QML in the language that was chosen.

A view and nothing else: `Preferences` owns the choice and writes it to disk,
this turns that choice into words. Keeping the ~45 phrases out of
`preferences.py` is what keeps that file about one subject.
"""

from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtQml import QmlElement, QmlSingleton

from diario.bridge.preferences import Preferences
from diario.core import strings as tables
from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
    provided,
)


@QmlElement
@QmlSingleton
class Strings(QObject):
    """Every phrase in the language in force, and the dates to match."""

    _qml_instance: Strings | None = None

    textChanged = Signal()

    def __init__(
        self, preferences: Preferences, *, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._preferences = preferences
        self._preferences.languageChanged.connect(self.textChanged)

    @staticmethod
    def create(_engine) -> Strings:
        """Hands QML the words `main()` or a test configured.

        Whoever loads an engine has to `provide` the `Preferences` first.
        `provided` returns a stashed instance and otherwise builds one without
        stashing it, so with nothing stashed this would read a second, private
        `Preferences` -- the picker would write to one and these words would be
        read off the other, and nothing on screen would ever retranslate.
        `main()`, `tests/conftest.py` and `tests/qml/test_parchment.py` all
        provide it first.
        """
        return provided(Strings, provided(Preferences))

    @Property("QVariantMap", notify=textChanged)
    def text(self) -> dict[str, str]:
        return tables.text_for(self._preferences.language)

    @Slot(str, str, result=str)
    def dateOf(self, iso_date: str, language: str) -> str:
        """An ISO date written out in `language`.

        The language is a parameter, not read off `Preferences` here, and
        that is the point: a Slot called inside a QML binding registers no
        dependency, so `Strings.dateOf(x, Preferences.language)` is what makes
        the binding re-run when someone changes languages.
        """

        try:
            return tables.format_date(iso_date, language)
        except ValueError:
            return ""
