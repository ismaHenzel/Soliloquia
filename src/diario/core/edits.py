"""Moving the marks when the text under them changes.

Highlights and chapter titles are offsets into a page's text. Writing in the
middle of a page pushes everything after the caret, and a mark that stayed put
would land on the wrong words -- so every edit is reduced to one span and the
marks are carried across it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from diario.core.page import Chapter


class Edit(NamedTuple):
    """One change to a page's text, as the marks lying over it have to see it.

    A tuple on purpose: this crosses no boundary that would need it to be
    anything else, and the offsets it carries are compared against plain
    tuples throughout the tests.
    """

    at: int
    removed: int
    inserted: int


def edit_span(old: str, new: str) -> Edit:
    """Reduce `old` becoming `new` to (at, removed, inserted).

    The editor hands over whole documents, not edits, so the edit has to be
    recovered: the common prefix is where it starts, the common suffix is what
    survived after it, and the rest is what was taken out and put in.
    """

    limit = min(len(old), len(new))

    at = 0
    while at < limit and old[at] == new[at]:
        at += 1

    # Bounded by `limit - at` so a repeated character cannot be counted in
    # both the prefix and the suffix ("aa" -> "a" would report two deletions).
    tail = 0
    while tail < limit - at and old[-1 - tail] == new[-1 - tail]:
        tail += 1

    return Edit(at, len(old) - at - tail, len(new) - at - tail)


def shift_offset(offset: int, edit: Edit) -> int:
    """Where `offset` ends up after `edit`."""

    if offset <= edit.at:
        return offset

    if offset >= edit.at + edit.removed:
        return offset + edit.inserted - edit.removed

    # Inside the text that was taken out: there is no "where it ended up", so
    # it collapses onto the edit point and the caller decides what that means.
    return edit.at


def shift_range(r: Sequence[int], edit: Edit) -> list[int] | None:
    """`r` carried across the edit, or None if the edit consumed it whole."""

    start = shift_offset(r[0], edit)
    end = shift_offset(r[1], edit)

    return None if start >= end else [start, end]


def shift_ranges(ranges: Sequence[Sequence[int]], edit: Edit) -> list[list[int]]:
    """Every range carried across the edit; the ones erased outright are gone."""

    moved = (shift_range(r, edit) for r in ranges)

    return [r for r in moved if r is not None]


def shift_chapters(chapters: Sequence[Chapter], edit: Edit) -> list[Chapter]:
    """Every chapter carried across the edit.

    A chapter whose title was erased is dropped: the title is the name, so
    what is left would be a section nothing can refer to. A chapter whose
    `close` was swallowed reopens instead of ending on its own title.
    """

    kept: list[Chapter] = []

    for chapter in chapters:
        title = shift_range([chapter["start"], chapter["end"]], edit)
        if title is None:
            continue

        close = chapter["close"]
        if close is not None:
            close = shift_offset(close, edit)
            if close <= title[1]:
                close = None

        kept.append({"start": title[0], "end": title[1], "close": close})

    return kept
