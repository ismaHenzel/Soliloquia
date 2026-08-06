"""Interface preferences, stored in the clear next to the diary.

Nothing here is private diary content, so it stays outside `diary.enc`:
the zoom level must survive even if the password is never entered.
"""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Property, QLocale, QObject, Signal
from PySide6.QtQml import QmlElement, QmlSingleton

from diario.bridge.diary_store import default_data_file
from diario.core import strings, theme
from diario.core.theme import (
    DEFAULT_FONT_SIZE,  # noqa: F401  re-exported for the tests and callers
    MAX_FONT_SIZE,  # noqa: F401  re-exported for the tests and callers
    MIN_FONT_SIZE,  # noqa: F401  re-exported for the tests and callers
)
from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
    provided,
)


def default_preferences_file() -> Path:
    return default_data_file().parent / "preferences.json"


def system_locale_name() -> str:
    """The locale the system was started in, as `pt_BR`.

    A function of its own so the tests can answer for a machine they are not
    running on -- and so `strings.py` keeps importing no Qt.
    """

    return QLocale.system().name()


def _as_text(value: object) -> str:
    """A string from whatever the file held there -- numbers and nulls included."""

    return value if isinstance(value, str) else ""


def _as_flag(value: object, default: bool) -> bool:
    """The stored flag, and the default for anything that is not one.

    JSON's `true` and `false` and nothing else: a file holding "sim" or 1 there
    was not written by this program, and guessing what it meant is how a
    preference silently flips on someone.
    """

    return value if isinstance(value, bool) else default


def _clamped_size(value: object) -> int:
    """The stored size, in range -- and the default for anything that is not one.

    `OverflowError` because `1e400` is ordinary JSON that Python reads as
    `inf`, and `int(inf)` raises neither of the other two. It looked exotic
    enough to leave out and is exactly the sort of thing a half-written file
    ends with; a preferences file must never be worth a traceback.
    """

    try:
        return theme.clamp_font_size(int(value))  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return theme.DEFAULT_FONT_SIZE


@QmlElement
@QmlSingleton
class Preferences(QObject):
    """Interface preferences, read key by key.

    A damaged value falls back to its own default without taking the rest of
    the file with it: the diary is worth more than the file beside it, and a
    colour someone's disk corrupted must not cost them their font size.
    """

    _qml_instance: Preferences | None = None

    fontSizeChanged = Signal()
    modeChanged = Signal()
    handChanged = Signal()
    colorsChanged = Signal()
    edgesChanged = Signal()
    languageChanged = Signal()

    def __init__(
        self, path: Path | None = None, *, parent: QObject | None = None
    ) -> None:
        super().__init__(parent)
        self._path = Path(path) if path is not None else default_preferences_file()

        stored = self._stored()
        stored_mode = stored.get("mode")
        self._font_size = _clamped_size(stored.get("fontSize"))
        self._mode = stored_mode if stored_mode in theme.MODES else theme.LIGHT
        self._hand = theme.hand_by_id(_as_text(stored.get("hand")))["id"]
        self._torn_edges = _as_flag(stored.get("tornEdges"), theme.DEFAULT_TORN_EDGES)
        self._language = self._stored_language(stored)
        self._colors = {mode: self._stored_pair(stored, mode) for mode in theme.MODES}

    @staticmethod
    def create(_engine) -> Preferences:
        """Hands QML the preferences `main()` or a test configured."""
        return provided(Preferences)

    # ------------------------------------------------------------ the size
    @Property(int, notify=fontSizeChanged)
    def fontSize(self) -> int:
        return self._font_size

    @fontSize.setter
    def fontSize(self, value: int) -> None:
        value = theme.clamp_font_size(int(value))
        if value == self._font_size:
            return

        self._font_size = value
        self.fontSizeChanged.emit()
        self._save()

    @Property(int, notify=fontSizeChanged)
    def apparentFontSize(self) -> int:
        return theme.stored_to_apparent(self._font_size)

    @apparentFontSize.setter
    def apparentFontSize(self, value: int) -> None:
        self.fontSize = theme.apparent_to_stored(int(value))

    @Property(int, constant=True)
    def minApparentSize(self) -> int:
        return theme.MIN_APPARENT_SIZE

    @Property(int, constant=True)
    def maxApparentSize(self) -> int:
        return theme.MAX_APPARENT_SIZE

    @Property(int, constant=True)
    def fontSizeStep(self) -> int:
        return theme.FONT_SIZE_STEP

    @Property(int, constant=True)
    def minFontSize(self) -> int:
        return theme.MIN_FONT_SIZE

    @Property(int, constant=True)
    def maxFontSize(self) -> int:
        return theme.MAX_FONT_SIZE

    # ------------------------------------------------------------ the hand
    @Property(str, notify=handChanged)
    def hand(self) -> str:
        return self._hand

    @hand.setter
    def hand(self, value: str) -> None:
        chosen = theme.hand_by_id(_as_text(value))["id"]
        if chosen == self._hand:
            return

        self._hand = chosen
        self.handChanged.emit()
        self.fontSizeChanged.emit()  # handPixelSize moved with it
        self._save()

    @Property(str, notify=handChanged)
    def handFamily(self) -> str:
        return theme.hand_by_id(self._hand)["family"]

    @Property(int, notify=fontSizeChanged)
    def handPixelSize(self) -> int:
        """What the editor renders at: the stored size in this hand's units."""
        return round(self._font_size * theme.hand_by_id(self._hand)["scale"])

    @Property(list, constant=True)
    def hands(self) -> list[dict[str, str]]:
        return [
            {"id": hand["id"], "name": hand["name"], "family": hand["family"]}
            for hand in theme.HANDS
        ]

    # ------------------------------------------------------------ the edges
    @Property(bool, notify=edgesChanged)
    def tornEdges(self) -> bool:
        """Whether the diary's sheet is torn down its sides or cut straight."""
        return self._torn_edges

    @tornEdges.setter
    def tornEdges(self, value: bool) -> None:
        value = bool(value)
        if value == self._torn_edges:
            return

        self._torn_edges = value
        self.edgesChanged.emit()
        self._save()

    # --------------------------------------------------------- the language
    @Property(str, notify=languageChanged)
    def language(self) -> str:
        return self._language

    @language.setter
    def language(self, value: str) -> None:
        chosen = strings.language_by_id(_as_text(value))["id"]
        if chosen == self._language:
            return

        self._language = chosen
        self.languageChanged.emit()
        self._save()

    @Property(str, notify=languageChanged)
    def locale(self) -> str:
        """What `Qt.locale()` is given for the calendar's months and weekdays."""
        return strings.language_by_id(self._language)["locale"]

    @Property(list, constant=True)
    def languages(self) -> list[dict[str, str]]:
        return [
            {"id": language["id"], "name": language["name"]}
            for language in strings.LANGUAGES
        ]

    # ---------------------------------------------------------- the colours
    @Property(str, notify=modeChanged)
    def mode(self) -> str:
        return self._mode

    @mode.setter
    def mode(self, value: str) -> None:
        if value not in theme.MODES or value == self._mode:
            return

        self._mode = value
        self.modeChanged.emit()
        self.colorsChanged.emit()
        self._save()

    @Property(str, notify=colorsChanged)
    def paperColor(self) -> str:
        return self._colors[self._mode]["paper"]

    @paperColor.setter
    def paperColor(self, value: str) -> None:
        self._set_color("paper", value)

    @Property(str, notify=colorsChanged)
    def penColor(self) -> str:
        return self._colors[self._mode]["pen"]

    @penColor.setter
    def penColor(self, value: str) -> None:
        self._set_color("pen", value)

    @Property("QVariantMap", notify=colorsChanged)
    def palette(self) -> dict[str, str]:
        pair = self._colors[self._mode]
        return theme.palette(self._mode, pair["paper"], pair["pen"])

    @Property("QVariantMap", notify=modeChanged)
    def swatches(self) -> dict[str, list[str]]:
        wells = theme.SWATCHES[self._mode]
        return {"pen": list(wells["pen"]), "paper": list(wells["paper"])}

    # ------------------------------------------------------------- internals
    def _set_color(self, slot: str, value: str) -> None:
        parsed = theme.parse_color(_as_text(value))
        if parsed is None or parsed == self._colors[self._mode][slot]:
            return

        self._colors[self._mode][slot] = parsed
        self.colorsChanged.emit()
        self._save()

    def _stored(self) -> dict:
        """Whatever the file holds, as a mapping -- empty if it holds nothing."""
        try:
            loaded = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

        return loaded if isinstance(loaded, dict) else {}

    @staticmethod
    def _stored_language(stored: dict) -> str:
        """The language chosen before, or the one the system asks for.

        Only a language nobody offers falls through to the system: a person
        who chose Portuguese on an English machine chose it on purpose.
        """

        saved = _as_text(stored.get("language"))
        if any(language["id"] == saved for language in strings.LANGUAGES):
            return saved

        return strings.language_for_locale(system_locale_name())

    @staticmethod
    def _stored_pair(stored: dict, mode: str) -> dict[str, str]:
        """This mode's paper and pen, each falling back on its own."""
        defaults = theme.defaults_for(mode)
        saved = stored.get(mode)
        if not isinstance(saved, dict):
            return defaults

        return {
            slot: theme.parse_color(_as_text(saved.get(slot))) or default
            for slot, default in defaults.items()
        }

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps(
                    {
                        "fontSize": self._font_size,
                        "mode": self._mode,
                        "hand": self._hand,
                        "tornEdges": self._torn_edges,
                        "language": self._language,
                        **self._colors,
                    }
                ),
                encoding="utf-8",
            )
        except OSError:
            pass  # an unwritable home must never block writing in the diary
