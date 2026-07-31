from diario.chapters import (
    chapter_at,
    chapter_extent,
    chapters_of,
    close_chapter,
    open_chapter,
    title_of,
    unclosed_at,
)

TEXT = "Hoje A VIAGEM comecou bem. E OUTRO CAPITULO veio depois."
#       0    5       13          27  29


def _page(text=TEXT, chapters=(), date="2026-03-03"):
    return {
        "date": date,
        "text": text,
        "highlights": [],
        "chapters": [dict(c) for c in chapters],
    }


def _chapter(start, end, close=None):
    return {"start": start, "end": end, "close": close}


# --------------------------------------------------------- chapter_extent


def test_a_lone_chapter_runs_to_the_end_of_the_page():
    page = _page(chapters=[_chapter(5, 13)])

    assert chapter_extent(page, 0) == (5, len(TEXT))


def test_a_chapter_ends_where_the_next_one_begins():
    page = _page(chapters=[_chapter(5, 13), _chapter(29, 43)])

    assert chapter_extent(page, 0) == (5, 29)
    assert chapter_extent(page, 1) == (29, len(TEXT))


def test_an_explicit_close_ends_the_chapter_early():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert chapter_extent(page, 0) == (5, 26)


def test_a_close_past_the_next_chapter_is_limited_by_it():
    """Two chapters cannot overlap, whatever the stored close says."""
    page = _page(chapters=[_chapter(5, 13, close=50), _chapter(29, 43)])

    assert chapter_extent(page, 0) == (5, 29)


# ------------------------------------------------------------ chapter_at


def test_chapter_at_finds_the_chapter_covering_an_offset():
    page = _page(chapters=[_chapter(5, 13), _chapter(29, 43)])

    assert chapter_at(page, 20) == _chapter(5, 13)
    assert chapter_at(page, 35) == _chapter(29, 43)


def test_text_before_the_first_chapter_belongs_to_none():
    page = _page(chapters=[_chapter(5, 13)])

    assert chapter_at(page, 2) is None


def test_text_after_a_closed_chapter_belongs_to_none():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert chapter_at(page, 40) is None


def test_the_very_end_of_the_page_is_inside_the_last_chapter():
    """The caret sitting past the last character is still writing in it."""
    page = _page(chapters=[_chapter(5, 13)])

    assert chapter_at(page, len(TEXT)) == _chapter(5, 13)


# ---------------------------------------------------------- open_chapter


def test_opening_a_chapter_leaves_the_previous_one_alone():
    """ "The previous chapter closed" is the next one's start, not an edit."""
    page = _page(chapters=[_chapter(5, 13)])

    assert open_chapter(page, 29, 43) == [_chapter(5, 13), _chapter(29, 43)]


def test_chapters_come_back_sorted_by_start():
    page = _page(chapters=[_chapter(29, 43)])

    assert open_chapter(page, 5, 13) == [_chapter(5, 13), _chapter(29, 43)]


def test_opening_over_an_existing_title_replaces_it():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert open_chapter(page, 8, 20) == [_chapter(8, 20)]


def test_opening_does_not_mutate_the_page():
    page = _page(chapters=[_chapter(5, 13)])
    open_chapter(page, 29, 43)

    assert page["chapters"] == [_chapter(5, 13)]


# --------------------------------------------------- unclosed / close


def test_unclosed_at_finds_an_open_chapter():
    page = _page(chapters=[_chapter(5, 13)])

    assert unclosed_at(page, 20) == 0


def test_unclosed_at_ignores_an_already_closed_chapter():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert unclosed_at(page, 20) is None


def test_unclosed_at_outside_any_chapter_is_none():
    page = _page(chapters=[_chapter(5, 13)])

    assert unclosed_at(page, 2) is None


def test_closing_writes_the_caret_position():
    page = _page(chapters=[_chapter(5, 13)])

    assert close_chapter(page, 26) == [_chapter(5, 13, close=26)]


def test_closing_cannot_end_a_chapter_inside_its_own_title():
    page = _page(chapters=[_chapter(5, 13)])

    assert close_chapter(page, 8) == [_chapter(5, 13, close=13)]


def test_closing_outside_any_chapter_changes_nothing():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert close_chapter(page, 40) == [_chapter(5, 13, close=26)]


# ----------------------------------------------------- titles and refs


def test_title_of_reads_the_page_text():
    page = _page(chapters=[_chapter(5, 13)])

    assert title_of(page, page["chapters"][0]) == "A VIAGEM"


def test_chapters_of_walks_every_page_in_order():
    pages = [
        _page(chapters=[_chapter(5, 13)], date="2026-03-03"),
        _page(chapters=[_chapter(29, 43)], date="2026-03-04"),
    ]
    refs = chapters_of(pages)

    assert [(ref.date, ref.title) for ref in refs] == [
        ("2026-03-03", "A VIAGEM"),
        ("2026-03-04", "OUTRO CAPITULO"),
    ]
