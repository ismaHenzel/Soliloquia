"""Moving the marks when the text under them changes.

Highlights and chapter titles are offsets into a page's text. Writing in the
middle of a page pushes everything after the caret, and a mark that stayed put
would land on the wrong words -- so every edit is reduced to one span and the
marks are carried across it.
"""

from __future__ import annotations

from collections.abc import Sequence

from diario.core.page import Chapter


def edit_span(old: str, new: str) -> tuple[int, int, int]:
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

    return at, len(old) - at - tail, len(new) - at - tail


def shift_offset(offset: int, at: int, removed: int, inserted: int) -> int:
    """Where `offset` ends up after the edit described by the other three."""

    if offset <= at:
        return offset

    if offset >= at + removed:
        return offset + inserted - removed

    # Inside the text that was taken out: there is no "where it ended up", so
    # it collapses onto the edit point and the caller decides what that means.
    return at


def shift_range(
    r: Sequence[int], at: int, removed: int, inserted: int
) -> list[int] | None:
    """`r` carried across the edit, or None if the edit consumed it whole."""

    start = shift_offset(r[0], at, removed, inserted)
    end = shift_offset(r[1], at, removed, inserted)

    return None if start >= end else [start, end]


def shift_ranges(
    ranges: Sequence[Sequence[int]], at: int, removed: int, inserted: int
) -> list[list[int]]:
    """Every range carried across the edit; the ones erased outright are gone."""

    moved = (shift_range(r, at, removed, inserted) for r in ranges)

    return [r for r in moved if r is not None]


def shift_chapters(
    chapters: Sequence[Chapter], at: int, removed: int, inserted: int
) -> list[Chapter]:
    """Every chapter carried across the edit.

    A chapter whose title was erased is dropped: the title is the name, so
    what is left would be a section nothing can refer to. A chapter whose
    `close` was swallowed reopens instead of ending on its own title.
    """

    kept: list[Chapter] = []

    for chapter in chapters:
        title = shift_range([chapter["start"], chapter["end"]], at, removed, inserted)
        if title is None:
            continue

        close = chapter["close"]
        if close is not None:
            close = shift_offset(close, at, removed, inserted)
            if close <= title[1]:
                close = None

        kept.append({"start": title[0], "end": title[1], "close": close})

    return kept
