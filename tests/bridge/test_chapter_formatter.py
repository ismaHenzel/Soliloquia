from PySide6.QtGui import QFont, QTextDocument

from diario.bridge.chapter_formatter import TITLE_SCALE, ChapterFormatter, block_spans

# ------------------------------------------------------------ block_spans


def test_a_range_inside_one_block_becomes_offset_and_length():
    assert block_spans([(5, 13)], block_start=0, block_length=40) == [(5, 8)]


def test_a_range_in_a_later_block_is_rebased_onto_it():
    assert block_spans([(45, 53)], block_start=40, block_length=40) == [(5, 8)]


def test_a_range_in_another_block_is_dropped():
    assert block_spans([(5, 13)], block_start=40, block_length=40) == []


def test_a_range_crossing_into_the_block_is_clipped():
    assert block_spans([(35, 45)], block_start=40, block_length=40) == [(0, 5)]


def test_a_range_crossing_out_of_the_block_is_clipped():
    assert block_spans([(75, 90)], block_start=40, block_length=40) == [(35, 5)]


def test_every_range_is_considered():
    spans = block_spans([(0, 4), (10, 12)], block_start=0, block_length=40)

    assert spans == [(0, 4), (10, 2)]


# ------------------------------------------------------- ChapterFormatter


def _document(text, pixel_size=40):
    document = QTextDocument()
    font = QFont("Tangerine")
    font.setPixelSize(pixel_size)
    font.setBold(True)
    document.setDefaultFont(font)
    document.setPlainText(text)
    return document


def _height(document):
    return document.documentLayout().documentSize().height()


def test_a_title_makes_its_line_taller(qapp):
    """The whole feature is invisible if this does not happen on screen."""
    document = _document("Hoje A VIAGEM comecou")
    plain = _height(document)

    formatter = ChapterFormatter()
    formatter.setDocument(document)
    formatter.ranges = [[5, 13]]

    assert _height(document) > plain


def test_the_title_keeps_the_diary_hand(qapp):
    """Setting a whole QFont would silently replace Tangerine with the default."""
    document = _document("Hoje A VIAGEM comecou")

    formatter = ChapterFormatter()
    formatter.setDocument(document)
    formatter.ranges = [[5, 13]]

    applied = document.firstBlock().layout().formats()
    assert applied, "no character format reached the block"
    assert all(run.format.fontFamilies() is None for run in applied)


def test_the_title_scales_with_the_reader_zoom(qapp):
    document = _document("Hoje A VIAGEM comecou", pixel_size=20)
    formatter = ChapterFormatter()
    formatter.setDocument(document)
    formatter.ranges = [[5, 13]]
    small = _height(document)

    formatter.baseSize = 60

    assert _height(document) > small


def test_no_ranges_leaves_the_text_alone(qapp):
    document = _document("Hoje A VIAGEM comecou")
    plain = _height(document)

    formatter = ChapterFormatter()
    formatter.setDocument(document)
    formatter.ranges = []

    assert _height(document) == plain


def test_title_scale_is_bigger_than_the_body():
    assert TITLE_SCALE > 1
