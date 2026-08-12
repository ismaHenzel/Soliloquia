"""Chapters: a titled section of one page.

A chapter never spans two pages, because its offsets index the text of one.
Where it ends is computed rather than stored -- the next chapter's title is
the natural boundary, so "starting a chapter closes the previous one" is not
an action anything has to perform.

Every function here that returns chapters returns copies: the list is new and
so are the dicts in it. Three of the four used to hand back the page's own
dicts, and a caller that wrote a `close` into the result wrote it into the
page. Nothing did -- which is why nothing caught it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from diario.core.page import Chapter, Page


class ChapterRef(NamedTuple):
    """A chapter with its name resolved, ready to be listed away from its page."""

    date: str
    title: str
    start: int
    end: int


def title_of(page: Page, chapter: Chapter) -> str:
    """The chapter's name, which is a slice of the page's own text."""

    return page["text"][chapter["start"] : chapter["end"]]


def chapter_extent(page: Page, index: int) -> tuple[int, int]:
    """The half-open span [title start, chapter end) of the index-th chapter.

    The end is whichever comes first: the next chapter's title, an explicit
    close, or the end of the page.
    """

    chapters = page["chapters"]
    chapter = chapters[index]

    limit = (
        chapters[index + 1]["start"] if index + 1 < len(chapters) else len(page["text"])
    )
    close = chapter["close"]

    return chapter["start"], limit if close is None else min(close, limit)


def _covers(page: Page, index: int, offset: int) -> bool:
    """Whether the index-th chapter contains `offset`.

    The span is half-open, except at the very end of the page: a caret parked
    past the last character is still writing inside the last chapter.
    """

    start, end = chapter_extent(page, index)

    return start <= offset < end or (offset == end == len(page["text"]))


def chapter_at(page: Page, offset: int) -> Chapter | None:
    """The chapter `offset` falls in, or None if it belongs to no chapter."""

    return next(
        (
            chapter
            for index, chapter in enumerate(page["chapters"])
            if _covers(page, index, offset)
        ),
        None,
    )


def unclosed_at(page: Page, offset: int) -> int | None:
    """Index of the chapter covering `offset` that was never finished.

    This is what "Finalizar Capítulo" can act on: a chapter already closed has
    nothing to finish, and text outside every chapter has nothing to close.
    """

    return next(
        (
            index
            for index, chapter in enumerate(page["chapters"])
            if chapter["close"] is None and _covers(page, index, offset)
        ),
        None,
    )


def open_chapter(page: Page, start: int, end: int) -> list[Chapter]:
    """The page's chapters with a new one titled [start, end).

    Nothing is done to the chapter before it: the new title *is* where the
    old one now ends. A title laid over an existing one replaces it, since
    two chapters cannot share a word of their names.
    """

    kept: list[Chapter] = [
        dict(chapter)
        for chapter in page["chapters"]
        if chapter["end"] <= start or chapter["start"] >= end
    ]
    fresh: Chapter = {"start": start, "end": end, "close": None}

    return sorted([*kept, fresh], key=lambda chapter: chapter["start"])


def titled_at(page: Page, start: int, end: int) -> int | None:
    """Index of the chapter whose *title* the span [start, end) touches.

    Overlap rather than an exact match: this is what the selection bar asks
    before offering to undo a chapter, and nobody re-selects a title to the
    character. The body of a chapter is deliberately not enough -- a sentence
    the chapter happens to hold must not offer to take the chapter away.
    """

    return next(
        (
            index
            for index, chapter in enumerate(page["chapters"])
            if chapter["start"] < end and start < chapter["end"]
        ),
        None,
    )


def remove_chapter(page: Page, start: int, end: int) -> list[Chapter]:
    """The page's chapters without the one titled inside [start, end).

    Only the chapter goes; the words stay. Nothing has to be re-opened for
    the text it held, either: a chapter ends where the next one begins, so
    taking one away is already what makes the one before it run on.
    """

    index = titled_at(page, start, end)

    return [
        dict(chapter)
        for i, chapter in enumerate(page["chapters"])
        if index is None or i != index
    ]


def close_chapter(page: Page, at: int) -> list[Chapter]:
    """The page's chapters with the open one covering `at` finished there.

    A chapter cannot be made to end inside its own title, so the close is
    never earlier than the title's end.
    """

    chapters: list[Chapter] = [dict(chapter) for chapter in page["chapters"]]
    index = unclosed_at(page, at)

    if index is not None:
        chapters[index]["close"] = max(at, chapters[index]["end"])

    return chapters


def chapters_of(pages: Sequence[Page]) -> list[ChapterRef]:
    """Every chapter in the diary, oldest first.

    Pages arrive sorted by date and each page's chapters sorted by start, so
    this comes out in the order they were written.
    """

    return [
        ChapterRef(
            date=page["date"],
            title=title_of(page, chapter),
            start=chapter["start"],
            end=chapter["end"],
        )
        for page in pages
        for chapter in page["chapters"]
    ]
