import json

import pytest

from diario.page import (
    DiaryFormatError,
    blank_page,
    format_date_pt,
    load_pages,
    toggle_range,
)


def _payload(pages):
    return json.dumps({"pages": pages}).encode("utf-8")


def test_blank_page_has_both_mark_lists():
    assert blank_page("2026-07-20") == {
        "date": "2026-07-20",
        "text": "",
        "highlights": [],
        "chapters": [],
    }


def test_load_pages_backfills_missing_chapters():
    payload = _payload([{"date": "2026-07-20", "text": "oi", "highlights": []}])

    assert load_pages(payload, "2026-07-20")[0]["chapters"] == []


def test_load_pages_keeps_stored_chapters():
    stored = [{"start": 0, "end": 2, "close": None}]
    payload = _payload(
        [{"date": "2026-07-20", "text": "oi", "highlights": [], "chapters": stored}]
    )

    assert load_pages(payload, "2026-07-20")[0]["chapters"] == stored


def test_load_pages_sorts_by_date_and_appends_today():
    payload = _payload(
        [
            {"date": "2026-07-19", "text": "b", "highlights": []},
            {"date": "2026-07-18", "text": "a", "highlights": []},
        ]
    )
    pages = load_pages(payload, "2026-07-20")

    assert [page["date"] for page in pages] == [
        "2026-07-18",
        "2026-07-19",
        "2026-07-20",
    ]


def test_load_pages_keeps_todays_page_when_it_already_exists():
    payload = _payload([{"date": "2026-07-20", "text": "hoje", "highlights": []}])
    pages = load_pages(payload, "2026-07-20")

    assert len(pages) == 1
    assert pages[0]["text"] == "hoje"


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b"nao e json",
        b"{}",
        b'{"pages": 3}',
        b'{"pages": [{"text": "sem data"}]}',
        b"\xff\xfe",
    ],
)
def test_load_pages_rejects_anything_that_is_not_a_diary(payload):
    with pytest.raises(DiaryFormatError):
        load_pages(payload, "2026-07-20")


def test_format_date_pt_writes_the_month_out():
    assert format_date_pt("2026-03-03") == "3 de março de 2026"


def test_toggle_range_adds_to_clean_text():
    assert toggle_range([], 0, 4) == [[0, 4]]


def test_toggle_range_keeps_the_result_sorted():
    assert toggle_range([[10, 12]], 0, 4) == [[0, 4], [10, 12]]


def test_toggle_range_removes_every_overlap():
    assert toggle_range([[0, 4], [3, 8], [20, 24]], 2, 6) == [[20, 24]]


def test_toggle_range_treats_touching_ranges_as_separate():
    assert toggle_range([[0, 4]], 4, 8) == [[0, 4], [4, 8]]


def test_toggle_range_does_not_mutate_its_argument():
    ranges = [[0, 4]]
    toggle_range(ranges, 10, 12)

    assert ranges == [[0, 4]]
