"""Interface preferences, stored in the clear next to the diary.

Nothing here is private diary content, so it stays outside `diary.enc`:
the zoom level must survive even if the password is never entered.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

from PySide6.QtCore import Property, QObject, Signal
from PySide6.QtQml import QmlElement, QmlSingleton

from diario.diary_store import default_data_file
from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
    provided,
)

DEFAULT_FONT_SIZE: Final = 38
MIN_FONT_SIZE: Final = 16
MAX_FONT_SIZE: Final = 72
FONT_SIZE_STEP: Final = 2


def default_preferences_file() -> Path:
    return default_data_file().parent / "preferences.json"


def clamp_font_size(size: int) -> int:
    """Return `size` pulled back inside the range the UI offers."""

    return max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, size))


def parse_font_size(text: str) -> int | None:
    """Return the clamped size stored in `text`, or None if it is unusable.

    Anything unreadable means "use the default": a preferences file is worth
    far less than the diary it sits next to, and is not worth an error dialog.
    """

    try:
        return clamp_font_size(int(json.loads(text)["fontSize"]))
    except (ValueError, TypeError, KeyError):
        return None


@QmlElement
@QmlSingleton
class Preferences(QObject):
    _qml_instance: Preferences | None = None

    fontSizeChanged = Signal()

    def __init__(
        self, path: Path | None = None, *, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._path = Path(path) if path is not None else default_preferences_file()
        self._font_size = self._stored_font_size()

    @staticmethod
    def create(_engine) -> Preferences:
        """Hands QML the preferences `main()` or a test configured."""
        return provided(Preferences)

    @Property(int, notify=fontSizeChanged)
    def fontSize(self) -> int:
        return self._font_size

    @fontSize.setter
    def fontSize(self, value: int) -> None:
        value = clamp_font_size(int(value))
        if value == self._font_size:
            return

        self._font_size = value
        self.fontSizeChanged.emit()
        self._save()

    @Property(int, constant=True)
    def minFontSize(self) -> int:
        return MIN_FONT_SIZE

    @Property(int, constant=True)
    def maxFontSize(self) -> int:
        return MAX_FONT_SIZE

    @Property(int, constant=True)
    def fontSizeStep(self) -> int:
        return FONT_SIZE_STEP

    # ------------------------------------------------------------- internals
    def _stored_font_size(self) -> int:
        """The size on disk, or the default when there is nothing usable there."""
        try:
            text = self._path.read_text(encoding="utf-8")
        except OSError:
            return DEFAULT_FONT_SIZE

        stored = parse_font_size(text)

        return DEFAULT_FONT_SIZE if stored is None else stored

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps({"fontSize": self._font_size}), encoding="utf-8"
            )
        except OSError:
            pass  # an unwritable home must never block writing in the diary
