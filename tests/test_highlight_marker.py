from PySide6.QtGui import QTextCharFormat, QTextDocument

from diario.highlight_marker import HighlightMarker


def _underlined_spans(doc):
    """Returns [(block_number, start_in_block, length)] of wave-underlined runs."""
    spans = []
    block = doc.firstBlock()
    while block.isValid():
        for fr in block.layout().formats():
            style = fr.format.underlineStyle()
            if style == QTextCharFormat.UnderlineStyle.WaveUnderline:
                spans.append((block.blockNumber(), fr.start, fr.length))
        block = block.next()
    return spans


def test_single_block_highlight(qapp):
    doc = QTextDocument("uma frase memorável")
    marker = HighlightMarker()
    marker.attach(doc)
    marker.ranges = [[4, 10]]
    assert _underlined_spans(doc) == [(0, 4, 6)]


def test_highlight_spanning_blocks(qapp):
    doc = QTextDocument("primeira\nsegunda")
    marker = HighlightMarker()
    marker.attach(doc)
    # global offsets: "primeira"=0..8, block 2 starts at 9
    marker.ranges = [[6, 12]]
    assert _underlined_spans(doc) == [(0, 6, 2), (1, 0, 3)]


def test_clearing_ranges_removes_underlines(qapp):
    doc = QTextDocument("texto")
    marker = HighlightMarker()
    marker.attach(doc)
    marker.ranges = [[0, 5]]
    marker.ranges = []
    assert _underlined_spans(doc) == []
