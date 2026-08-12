from diario.core.chapters import ChapterRef
from diario.core.search import (
    _fold_char,
    filter_chapters,
    find_occurrences,
    fold,
    snippet_around,
    written_dates,
)


def _page(text, chapters=(), date="2026-03-03"):
    return {
        "date": date,
        "text": text,
        "highlights": [],
        "chapters": [dict(c) for c in chapters],
    }


def _chapter(start, end, close=None):
    return {"start": start, "end": end, "close": close}


# ------------------------------------------------------------------ fold


def test_fold_drops_accents_and_case():
    assert fold("MARÇO") == "marco"


def test_fold_keeps_one_character_per_character():
    """Offsets index the original text, so a fold that resized it would lie."""
    for word in ("março", "AÇÃO", "coração", "ß", "straße"):
        assert len(fold(word)) == len(word)


def test_fold_decides_every_character_on_its_own():
    """Offsets index the original text, so what matters is not that the whole
    string keeps its length but that every character does. A fold that expanded
    a ligature and contracted an accent in the same string kept the total and
    still shifted every offset between the two."""
    for text in ("ß", "ﬁ", "straße", "eﬁciente", "é", "ﬁé", "março", ""):
        assert fold(text) == "".join(_fold_char(char) for char in text), repr(text)


# -------------------------------------------------------- find_occurrences


def test_a_word_is_found_ignoring_accent_and_case():
    pages = [_page("naquela manhã de março, quando")]
    found = find_occurrences(pages, "MARCO")

    assert len(found) == 1
    assert found[0].start == 17


def test_a_word_is_found_at_the_offset_it_really_starts_at():
    """A ligature expands and a split-off accent contracts; folding the page as
    one string kept the total length and moved the match one character right,
    which is the span the screen then scrolled to and highlighted."""
    pages = [_page("ﬁcha do café")]
    found = find_occurrences(pages, "cha")

    assert len(found) == 1
    assert pages[0]["text"][found[0].start : found[0].end] == "cha"


def test_a_hit_inside_a_chapter_carries_its_title():
    pages = [_page("Hoje A VIAGEM comecou no mar.", chapters=[_chapter(5, 13)])]

    assert find_occurrences(pages, "mar")[0].title == "A VIAGEM"


def test_a_hit_outside_a_chapter_carries_no_title():
    """The date is the label there, and writing it out needs a language --
    which is the screen's, not this module's."""
    pages = [_page("nada de mar aqui", date="2026-04-12")]
    found = find_occurrences(pages, "mar")

    assert found[0].title is None
    assert found[0].date == "2026-04-12"


def test_two_hits_in_one_chapter_are_two_results():
    """Each one leads somewhere different, so each one is its own line."""
    pages = [_page("Hoje A VIAGEM: mar calmo, mar aberto.", chapters=[_chapter(5, 13)])]

    assert len(find_occurrences(pages, "mar")) == 2


def test_an_empty_query_finds_nothing():
    assert find_occurrences([_page("qualquer coisa")], "   ") == []


def test_results_come_out_oldest_first():
    pages = [
        _page("mar", date="2026-03-03"),
        _page("mar", date="2026-03-04"),
    ]

    assert [o.date for o in find_occurrences(pages, "mar")] == [
        "2026-03-03",
        "2026-03-04",
    ]


def test_the_limit_returns_one_extra_so_the_caller_can_say_there_are_more():
    pages = [_page("ma " * 10)]

    assert len(find_occurrences(pages, "ma", limit=3)) == 4


# --------------------------------------------------------- snippet_around


def test_a_short_page_is_shown_whole_without_ellipses():
    assert snippet_around("mar calmo", 0, 3) == "mar calmo"


def test_a_long_page_is_cut_with_ellipses_on_both_sides():
    text = "a" * 60 + " mar " + "b" * 60
    snippet = snippet_around(text, 61, 64)

    assert snippet.startswith("…")
    assert snippet.endswith("…")
    assert "mar" in snippet


def test_the_snippet_cuts_at_a_space_rather_than_mid_word():
    text = "palavraslongas " * 6 + "mar " + "outraspalavras " * 6
    snippet = snippet_around(text, text.index("mar"), text.index("mar") + 3)

    assert "palavraslongas" in snippet
    assert not snippet.lstrip("…").startswith("longas")


def test_newlines_become_spaces_so_the_snippet_stays_one_line():
    assert "\n" not in snippet_around("uma linha\noutra mar linha", 16, 19)


# -------------------------------------------- filter_chapters / dates


def _ref(title, date="2026-03-03"):
    return ChapterRef(date=date, title=title, start=0, end=len(title))


def test_filtering_chapters_ignores_accent_and_case():
    refs = [_ref("A VIAGEM"), _ref("Coração")]

    assert filter_chapters(refs, "coracao") == [refs[1]]


def test_filtering_matches_part_of_the_name():
    refs = [_ref("A VIAGEM")]

    assert filter_chapters(refs, "iage") == refs


def test_an_empty_chapter_query_lists_them_all():
    """The chapter view opens showing everything, which is the point of it."""
    refs = [_ref("A VIAGEM"), _ref("Coração")]

    assert filter_chapters(refs, "") == refs


def test_written_dates_lists_every_page():
    pages = [_page("a", date="2026-03-03"), _page("b", date="2026-03-05")]

    assert written_dates(pages) == ["2026-03-03", "2026-03-05"]
