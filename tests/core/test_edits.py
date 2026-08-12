from diario.core.edits import (
    Edit,
    edit_span,
    shift_chapters,
    shift_offset,
    shift_ranges,
)


def _chapter(start, end, close=None):
    return {"start": start, "end": end, "close": close}


# ------------------------------------------------------------- edit_span


def test_edit_span_of_an_insertion():
    assert edit_span("ab", "axb") == (1, 0, 1)


def test_edit_span_of_a_deletion():
    assert edit_span("axb", "ab") == (1, 1, 0)


def test_edit_span_of_a_replacement():
    assert edit_span("axb", "ayb") == (1, 1, 1)


def test_edit_span_of_an_append():
    assert edit_span("ab", "abc") == (2, 0, 1)


def test_edit_span_of_no_change():
    assert edit_span("abc", "abc") == (3, 0, 0)


def test_edit_span_of_writing_into_an_empty_page():
    assert edit_span("", "abc") == (0, 0, 3)


def test_edit_span_of_a_repeated_character():
    """The common prefix must not eat into the common suffix."""
    assert edit_span("aa", "a") == (1, 1, 0)


def test_edit_span_names_its_three_numbers():
    """The three travelled loose through four functions, and unpacking them in
    the wrong order was a wrong answer nothing would have caught. Still a tuple
    on purpose: the seven tests above compare against `(1, 0, 1)` and the
    comparison has to keep working."""
    edit = edit_span("ab", "axb")

    assert (edit.at, edit.removed, edit.inserted) == (1, 0, 1)
    assert edit == (1, 0, 1)


# ---------------------------------------------------------- shift_offset


def test_offset_before_the_edit_is_untouched():
    assert shift_offset(3, Edit(at=5, removed=0, inserted=7)) == 3


def test_offset_at_the_edit_point_is_untouched():
    assert shift_offset(5, Edit(at=5, removed=0, inserted=7)) == 5


def test_offset_after_an_insertion_moves_right():
    assert shift_offset(10, Edit(at=5, removed=0, inserted=7)) == 17


def test_offset_after_a_deletion_moves_left():
    assert shift_offset(10, Edit(at=2, removed=3, inserted=0)) == 7


def test_offset_inside_the_deleted_text_collapses_to_the_edit_point():
    assert shift_offset(4, Edit(at=2, removed=5, inserted=0)) == 2


# ---------------------------------------------------------- shift_ranges


def test_highlight_survives_text_inserted_before_it():
    assert shift_ranges([[5, 13]], Edit(at=0, removed=0, inserted=7)) == [[12, 20]]


def test_highlight_survives_text_inserted_after_it():
    assert shift_ranges([[5, 13]], Edit(at=20, removed=0, inserted=7)) == [[5, 13]]


def test_highlight_shrinks_when_part_of_it_is_deleted():
    assert shift_ranges([[5, 13]], Edit(at=8, removed=3, inserted=0)) == [[5, 10]]


def test_highlight_fully_deleted_is_dropped():
    assert shift_ranges([[5, 13]], Edit(at=0, removed=20, inserted=0)) == []


def test_shift_ranges_keeps_the_others():
    shifted = shift_ranges([[0, 2], [5, 13]], Edit(at=0, removed=20, inserted=0))

    assert shifted == []


# -------------------------------------------------------- shift_chapters


def test_chapter_title_travels_with_the_text_before_it():
    shifted = shift_chapters([_chapter(5, 13)], Edit(at=0, removed=0, inserted=7))

    assert shifted == [_chapter(12, 20)]


def test_chapter_close_travels_too():
    shifted = shift_chapters(
        [_chapter(5, 13, close=40)], Edit(at=0, removed=0, inserted=7)
    )

    assert shifted == [_chapter(12, 20, close=47)]


def test_erasing_the_title_erases_the_chapter():
    """The title is the name; without it there is no chapter left to point at."""
    assert shift_chapters([_chapter(5, 13)], Edit(at=5, removed=8, inserted=0)) == []


def test_a_chapter_whose_body_was_eaten_reopens():
    """close landing on the title means the body is gone, not that it ends there."""
    shifted = shift_chapters(
        [_chapter(5, 13, close=40)], Edit(at=13, removed=30, inserted=0)
    )

    assert shifted == [_chapter(5, 13, close=None)]


def test_shift_chapters_does_not_mutate_its_argument():
    chapters = [_chapter(5, 13, close=40)]
    shift_chapters(chapters, Edit(at=0, removed=0, inserted=7))

    assert chapters == [_chapter(5, 13, close=40)]
