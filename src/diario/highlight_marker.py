"""Straight sepia underline rendering for highlighted passages.

The underline is painted here, from the text layout's own geometry, rather
than asked of the text engine: the highlight ranges live outside the
document (in the store, saved with the page), and painting them keeps the
ink colour, thickness and distance from the baseline under our control.
"""

from __future__ import annotations

import contextlib
import math
from collections.abc import Iterator, Sequence
from typing import Final, NamedTuple

from PySide6.QtCore import Property, QLineF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPen,
    QTextBlock,
    QTextDocument,
    QTextLine,
)
from PySide6.QtQml import QmlElement
from PySide6.QtQuick import QQuickPaintedItem, QQuickTextDocument

from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
)

# QML hands over lists, Python hands over tuples; both are just pairs.
Ranges = Sequence[Sequence[int]]

INK_COLOR: Final = "#3a2418"

# Proportional to the line height so the stroke keeps its weight when the
# reader zooms with Ctrl+/Ctrl-, with a floor in pixels so it never thins
# out into an invisible hairline.
PEN_WIDTH_RATIO: Final = 0.05
MIN_PEN_WIDTH: Final = 1.2
BASELINE_GAP_RATIO: Final = 0.16


class UnderlineSegment(NamedTuple):
    """One visual line's worth of underline, in document coordinates."""

    x1: float
    x2: float
    baseline: float
    line_height: float


def pen_width_for(line_height: float) -> float:
    """Return the stroke width that suits a line of `line_height` pixels."""

    return max(MIN_PEN_WIDTH, line_height * PEN_WIDTH_RATIO)


def _cursor_x(line: QTextLine, position: int) -> float:
    """PySide returns (x, cursorPos) for the out-parameter overload."""

    value = line.cursorToX(position)

    return value[0] if isinstance(value, tuple) else value


def _blocks_in(document: QTextDocument, start: int, end: int) -> Iterator[QTextBlock]:
    """Yield every block the character span [start, end) touches."""

    block = document.findBlock(start)
    while block.isValid() and block.position() < end:
        yield block
        block = block.next()


def _lines_of(block: QTextBlock) -> Iterator[QTextLine]:
    """Yield each visual line the block wrapped into."""

    layout = block.layout()

    return (layout.lineAt(i) for i in range(layout.lineCount()))


def _segments_in_block(
    block: QTextBlock, start: int, end: int
) -> Iterator[UnderlineSegment]:
    """Yield one segment per visual line of `block` covered by [start, end)."""

    origin = block.layout().position()
    offset = block.position()
    lo = max(start - offset, 0)
    hi = min(end - offset, block.length() - 1)  # drop the block separator

    for line in _lines_of(block):
        line_lo = max(lo, line.textStart())
        line_hi = min(hi, line.textStart() + line.textLength())
        if line_lo >= line_hi:
            continue

        x1 = _cursor_x(line, line_lo)
        x2 = _cursor_x(line, line_hi)
        yield UnderlineSegment(
            x1=origin.x() + min(x1, x2),
            x2=origin.x() + max(x1, x2),
            baseline=origin.y() + line.y() + line.ascent(),
            line_height=line.height(),
        )


def underline_segments(
    document: QTextDocument | None, ranges: Ranges
) -> list[UnderlineSegment]:
    """Return one segment per visual line that any of `ranges` covers.

    A highlight can span several blocks and wrap across several lines within
    each, so one range rarely maps to one segment.
    """

    if document is None:
        return []

    document.documentLayout().documentSize()  # force layout so lines exist

    return [
        segment
        for start, end in ranges
        if start < end
        for block in _blocks_in(document, start, end)
        for segment in _segments_in_block(block, start, end)
    ]


def draw_underlines(
    painter: QPainter, document: QTextDocument | None, ranges: Ranges
) -> None:
    """Draw every highlighted run, in `document` coordinates."""

    if not ranges:
        return

    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    pen = QPen(QColor(INK_COLOR))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)

    for segment in underline_segments(document, ranges):
        gap = segment.baseline + segment.line_height * BASELINE_GAP_RATIO
        # Centred on a pixel row rather than on its edge: a thin horizontal
        # stroke straddling two rows antialiases into a grey smudge, while the
        # wave that came before had no crisp row to lose.
        y = math.floor(gap) + 0.5

        pen.setWidthF(pen_width_for(segment.line_height))
        painter.setPen(pen)
        # QLineF, not four floats: PySide would resolve those to the integer
        # overload and truncate the carefully chosen y.
        painter.drawLine(QLineF(segment.x1, y, segment.x2, y))


@QmlElement
class HighlightMarker(QQuickPaintedItem):
    documentChanged = Signal()
    rangesChanged = Signal()
    documentYChanged = Signal()

    def __init__(self, parent: QQuickPaintedItem | None = None) -> None:
        super().__init__(parent)
        self._quick_doc: QQuickTextDocument | None = None
        self._ranges: list[tuple[int, int]] = []
        self._document_y = 0.0
        self.setAntialiasing(True)

    @Property(QQuickTextDocument, notify=documentChanged)
    def document(self) -> QQuickTextDocument | None:
        return self._quick_doc

    @document.setter
    def document(self, quick_doc: QQuickTextDocument | None) -> None:
        self._detach()
        self._quick_doc = quick_doc

        if quick_doc is not None:
            for signal in _layout_signals(quick_doc):
                signal.connect(self._refresh)

        self.documentChanged.emit()
        self.update()

    @Property("QVariantList", notify=rangesChanged)
    def ranges(self) -> list[list[int]]:
        return [list(r) for r in self._ranges]

    @ranges.setter
    def ranges(self, value: Ranges) -> None:
        self._ranges = [(int(r[0]), int(r[1])) for r in value]
        self.rangesChanged.emit()
        self.update()

    @Property(float, notify=documentYChanged)
    def documentY(self) -> float:
        """Which line of the document sits at the top of this item.

        QQuickPaintedItem rasterises a surface the full size of the item, so
        letting the item span the whole document costs width x contentHeight
        pixels -- tens of megabytes once an entry grows long. Instead the item
        covers only the visible viewport and this says how far the text has
        been scrolled, so `paint` can offset the underline into place.
        """
        return self._document_y

    @documentY.setter
    def documentY(self, value: float) -> None:
        value = float(value)
        if value == self._document_y:
            return

        self._document_y = value
        self.documentYChanged.emit()
        self.update()

    def paint(self, painter: QPainter) -> None:
        if self._quick_doc is None:
            return

        painter.translate(0, -self._document_y)
        draw_underlines(painter, self._quick_doc.textDocument(), self._ranges)

    # ------------------------------------------------------------- internals
    def _refresh(self, *_) -> None:
        """Editing, wrapping and zooming all move the lines underneath us."""
        self.update()

    def _detach(self) -> None:
        if self._quick_doc is None:
            return

        for signal in _layout_signals(self._quick_doc):
            # Legally absent: a document already destroyed on the C++ side, or
            # one this item never managed to connect to in the first place.
            with contextlib.suppress(RuntimeError, TypeError):
                signal.disconnect(self._refresh)


def _layout_signals(quick_doc: QQuickTextDocument):
    """Every signal that means "the lines have moved" for this document."""

    doc = quick_doc.textDocument()
    layout = doc.documentLayout()

    return (doc.contentsChanged, layout.documentSizeChanged, layout.update)
