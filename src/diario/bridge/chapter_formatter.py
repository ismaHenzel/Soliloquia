"""Drawing chapter titles bigger, without putting the size in the document.

The title spans live in the store, saved with the page, exactly as the
highlight ranges do. A `QSyntaxHighlighter` is how Qt applies formatting that
is *not* part of the document: typing right after a title does not inherit the
larger body, and reassigning the editor's text on a page turn loses nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from PySide6.QtCore import Property, Signal
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QTextFormat
from PySide6.QtQml import QmlElement
from PySide6.QtQuick import QQuickTextDocument

from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
)

Ranges = Sequence[Sequence[int]]

TITLE_SCALE: Final = 1.35
DEFAULT_BASE_SIZE: Final = 38


def block_spans(
    ranges: Ranges, block_start: int, block_length: int
) -> list[tuple[int, int]]:
    """`ranges` clipped to one block, as the (offset, length) pairs setFormat wants.

    The store keeps offsets into the whole page; a highlighter is handed one
    block at a time and numbers everything from that block's own start.
    """

    block_end = block_start + block_length
    spans = []

    for start, end in ranges:
        low = max(start, block_start)
        high = min(end, block_end)
        if low < high:
            spans.append((low - block_start, high - low))

    return spans


@QmlElement
class ChapterFormatter(QSyntaxHighlighter):
    rangesChanged = Signal()
    baseSizeChanged = Signal()
    documentChanged = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._quick_doc: QQuickTextDocument | None = None
        self._ranges: list[tuple[int, int]] = []
        self._base_size = DEFAULT_BASE_SIZE

    @Property(QQuickTextDocument, notify=documentChanged)
    def document(self) -> QQuickTextDocument | None:
        return self._quick_doc

    @document.setter
    def document(self, quick_doc: QQuickTextDocument | None) -> None:
        self._quick_doc = quick_doc
        self.setDocument(None if quick_doc is None else quick_doc.textDocument())
        self.documentChanged.emit()

    @Property("QVariantList", notify=rangesChanged)
    def ranges(self) -> list[list[int]]:
        return [list(r) for r in self._ranges]

    @ranges.setter
    def ranges(self, value: Ranges) -> None:
        self._ranges = [(int(r[0]), int(r[1])) for r in value]
        self.rangesChanged.emit()
        self.rehighlight()

    @Property(int, notify=baseSizeChanged)
    def baseSize(self) -> int:
        """The handwriting size the title is scaled from, so Ctrl+/- reaches it."""
        return self._base_size

    @baseSize.setter
    def baseSize(self, value: int) -> None:
        value = int(value)
        if value == self._base_size:
            return

        self._base_size = value
        self.baseSizeChanged.emit()
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        if not self._ranges:
            return

        # Only the pixel size, never a whole QFont: setting a QFont would carry
        # its family and weight too, and quietly replace the diary's Tangerine
        # Bold with the platform default.
        title = QTextCharFormat()
        title.setProperty(
            QTextFormat.Property.FontPixelSize,
            round(self._base_size * TITLE_SCALE),
        )

        block_start = self.currentBlock().position()
        for offset, length in block_spans(self._ranges, block_start, len(text)):
            self.setFormat(offset, length, title)
