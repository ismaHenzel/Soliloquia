"""Finding a passage again, and saying where it was.

Unlocked, every page's plaintext is already in memory, so searching is a walk
over a list: no I/O, no per-page decryption, no index to keep. Nothing here
builds one -- if it ever hurts, that is the moment to reconsider.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from typing import Final, NamedTuple

from diario.core.chapters import ChapterRef, chapter_at, title_of
from diario.core.page import Page

SNIPPET_MARGIN: Final = 30
DEFAULT_LIMIT: Final = 200


class Occurrence(NamedTuple):
    """One place a query appears, with enough context to recognise it."""

    date: str

    # The chapter this fell inside, or None -- in which case the screen shows
    # the date, written out in whatever language is on. Formatting it here
    # would make this module, which is pure and takes no Qt, need a language.
    title: str | None

    snippet: str
    start: int
    end: int


def _fold_char(char: str) -> str:
    """`char` lowercased and stripped of its accent, if that stays one character."""

    bare = "".join(
        part
        for part in unicodedata.normalize("NFKD", char)
        if not unicodedata.combining(part)
    ).casefold()

    return bare if len(bare) == 1 else char


def fold(text: str) -> str:
    """`text` lowercased and unaccented, one character in for one character out.

    Searching for "marco" should find "março" -- but the offsets a match
    produces index the *original* text, so a fold that changed the length would
    make every result point at the wrong place.

    Folding the whole string at once costs one `normalize` call instead of one
    per character, which is what the search timer pays on every page of the
    diary. It is only safe when it comes back the same length: characters that
    fold to more than one (ß, ligatures) or to none (a combining accent already
    split off) would move every offset after them. When the length does not
    match, the per-character walk decides each one on its own and leaves the
    ones that would resize the text alone.

    A string holding one of each -- a ligature that grows and a split-off
    accent that shrinks -- comes back the same length and so takes the fast
    path, which folds the ligature the slow one would have left. That is the
    one case where the two disagree, and the fast one folds more, never less.
    """

    whole = "".join(
        part
        for part in unicodedata.normalize("NFKD", text)
        if not unicodedata.combining(part)
    ).casefold()

    if len(whole) == len(text):
        return whole

    return "".join(_fold_char(char) for char in text)


def snippet_around(
    text: str, start: int, end: int, margin: int = SNIPPET_MARGIN
) -> str:
    """The match with some room on each side, for a list to show out of context."""

    left = max(0, start - margin)
    right = min(len(text), end + margin)

    # Pull the cut inwards to a space: a snippet starting mid-word reads as a
    # typo rather than as an excerpt.
    if left > 0:
        space = text.find(" ", left, start)
        if space != -1:
            left = space + 1
    if right < len(text):
        space = text.rfind(" ", end, right)
        if space != -1:
            right = space

    body = " ".join(text[left:right].split())
    opening = "…" if left > 0 else ""
    closing = "…" if right < len(text) else ""

    return f"{opening}{body}{closing}"


def find_occurrences(
    pages: Sequence[Page], query: str, limit: int = DEFAULT_LIMIT
) -> list[Occurrence]:
    """Every place `query` appears, oldest first, at most `limit` + 1 of them.

    The one extra is deliberate: it lets the caller say honestly that there are
    more without counting the rest of the diary just to write that sentence.
    """

    if not query.strip():
        return []

    needle = fold(query)
    found: list[Occurrence] = []

    for page in pages:
        haystack = fold(page["text"])
        at = haystack.find(needle)

        while at != -1:
            end = at + len(needle)
            chapter = chapter_at(page, at)
            found.append(
                Occurrence(
                    date=page["date"],
                    title=title_of(page, chapter) if chapter is not None else None,
                    snippet=snippet_around(page["text"], at, end),
                    start=at,
                    end=end,
                )
            )
            if len(found) > limit:
                return found
            at = haystack.find(needle, end)

    return found


def filter_chapters(refs: Sequence[ChapterRef], query: str) -> list[ChapterRef]:
    """The chapters whose name contains `query`; all of them when it is empty."""

    needle = fold(query.strip())

    if not needle:
        return list(refs)

    return [ref for ref in refs if needle in fold(ref.title)]


def written_dates(pages: Sequence[Page]) -> list[str]:
    """The days the calendar may light up: the ones that have a page."""

    return [page["date"] for page in pages]
