"""Wavy sepia underline rendering for highlighted passages."""
from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal
from PySide6.QtGui import (QColor, QSyntaxHighlighter, QTextCharFormat,
                           QTextDocument)
from PySide6.QtQuick import QQuickTextDocument

INK_COLOR = "#3a2418"


class _WavyUnderliner(QSyntaxHighlighter):
    def __init__(self, document: QTextDocument, marker: "HighlightMarker"):
        super().__init__(document)
        self._marker = marker

    def highlightBlock(self, text: str) -> None:
        block_start = self.currentBlock().position()
        block_end = block_start + len(text)
        fmt = QTextCharFormat()
        fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
        fmt.setUnderlineColor(QColor(INK_COLOR))
        for start, end in self._marker._ranges:
            lo = max(start, block_start)
            hi = min(end, block_end)
            if lo < hi:
                self.setFormat(lo - block_start, hi - lo, fmt)


class HighlightMarker(QObject):
    documentChanged = Signal()
    rangesChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._quick_doc: QQuickTextDocument | None = None
        self._underliner: _WavyUnderliner | None = None
        self._ranges: list[tuple[int, int]] = []

    def attach(self, document: QTextDocument) -> None:
        self._underliner = _WavyUnderliner(document, self)

    @Property(QQuickTextDocument, notify=documentChanged)
    def document(self) -> QQuickTextDocument | None:
        return self._quick_doc

    @document.setter
    def document(self, quick_doc: QQuickTextDocument) -> None:
        self._quick_doc = quick_doc
        if quick_doc is not None:
            self.attach(quick_doc.textDocument())
        self.documentChanged.emit()

    @Property("QVariantList", notify=rangesChanged)
    def ranges(self) -> list:
        return [list(r) for r in self._ranges]

    @ranges.setter
    def ranges(self, value: list) -> None:
        self._ranges = [(int(r[0]), int(r[1])) for r in value]
        if self._underliner is not None:
            self._underliner.rehighlight()
        self.rangesChanged.emit()
