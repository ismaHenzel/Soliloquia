"""The diary's records, and the pure operations over them.

Split out of `diary_store.py` so the chapter, search and edit modules can
share `Page` without importing Qt -- and so their tests can run without a
password, a file or an event loop.
"""

from __future__ import annotations

import datetime
import json
from typing import Final, TypedDict

_MONTHS_PT: Final = (
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)


class Chapter(TypedDict):
    """A titled section of one page.

    `start` and `end` bound the title, which is a slice of the page's own
    text: the chapter's name is `text[start:end]` and is stored nowhere, so
    fixing a letter in the title renames the chapter everywhere at once.

    `close` is where the chapter was explicitly finished, or None while it is
    still open. Where an open chapter ends is not stored either -- see
    `chapters.chapter_extent`.
    """

    start: int
    end: int
    close: int | None


class Page(TypedDict):
    """One day's entry, exactly as it is stored inside the encrypted JSON."""

    date: str
    text: str
    highlights: list[list[int]]
    chapters: list[Chapter]


class DiaryFormatError(Exception):
    """The file decrypted, but what came out is not a diary document."""


def today_iso() -> str:
    return datetime.date.today().isoformat()


def blank_page(date: str) -> Page:
    """Return an empty entry for `date`."""

    return {"date": date, "text": "", "highlights": [], "chapters": []}


def format_date_pt(iso_date: str) -> str:
    """Return an ISO date written out in Portuguese: "20 de julho de 2026"."""

    date = datetime.date.fromisoformat(iso_date)

    return f"{date.day} de {_MONTHS_PT[date.month - 1]} de {date.year}"


def load_pages(payload: bytes, today: str) -> list[Page]:
    """Return every stored page, sorted by date, with `today`'s page last.

    Raises `DiaryFormatError` if the decrypted payload is not a diary document:
    the password was right, so the file itself is damaged.
    """

    try:
        stored = json.loads(payload.decode("utf-8"))["pages"]
        pages: list[Page] = sorted(stored, key=lambda page: page["date"])
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError, KeyError) as exc:
        raise DiaryFormatError(str(exc)) from exc

    for page in pages:
        # Both defaults are how a diary written by an older version opens
        # without a migration step.
        page.setdefault("highlights", [])
        page.setdefault("chapters", [])

    if not pages or pages[-1]["date"] != today:
        pages.append(blank_page(today))

    return pages


def toggle_range(ranges: list[list[int]], start: int, end: int) -> list[list[int]]:
    """Return `ranges` with whatever overlaps [start, end) removed, or it added.

    Highlighting is a toggle: selecting text that already carries an underline
    clears every underline it touches, and selecting clean text marks it.
    """

    kept = [r for r in ranges if r[1] <= start or r[0] >= end]

    if len(kept) < len(ranges):
        return kept

    return sorted([*ranges, [start, end]])
