# Capítulos e busca — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Capítulos marcados dentro de uma página, um painel de busca que sai da lateral com `Ctrl+P` (calendário, palavras, capítulos), e páginas passadas voltando a ser escrevíveis.

**Architecture:** O núcleo puro sai do `diary_store.py` para quatro módulos sem Qt (`page`, `edits`, `chapters`, `search`); o `DiaryStore` vira só a borda Qt que os expõe em `Property`/`Slot`. O título de capítulo é um intervalo de offsets no texto puro, renderizado maior por um `QSyntaxHighlighter` que só escreve `FontPixelSize` — a família Tangerine Bold continua vindo do editor. O painel é o `Parchment` existente em `horizontal: true`, deslizando pelo `x`.

**Tech Stack:** Python 3.12+, PySide6 6.11, QtQuick + QtQuick.Controls.Basic, pytest, ruff.

**Spec:** `docs/superpowers/specs/2026-07-30-capitulos-e-busca-design.md`

## Global Constraints

- `line-length = 88`, `target-version = "py312"` (`pyproject.toml`). Rode `uv run ruff format .` e `uv run ruff check .` antes de cada commit.
- Imports intra-pacote são **absolutos** (`from diario.x import y`). Relativos quebram o `pyside6-metaobjectdump` que o `tools/gen_qmltypes.py` roda.
- Toda classe exposta ao QML re-exporta `QML_IMPORT_NAME` e `QML_IMPORT_MAJOR_VERSION` de `diario.qmlmodule`, com `# noqa: F401`.
- Strings de interface são literais em português. O projeto não usa `qsTr()`.
- Animações usam `NumberAnimation`, nunca `Animator`.
- Cores, fontes e tamanhos vêm de `Theme` (`src/diario/qml/Theme.qml`). Nenhum literal de cor novo em QML.
- Todo arquivo QML novo entra no `src/diario/qml/qmldir`.
- Docstrings explicam **por quê**, não o quê — é a convenção de todo o repositório.
- Mensagens de commit em inglês, estilo conventional commits.
- Baseline da suíte: **104 testes em ~17 s**. Se passar de 30 s, algo foi introduzido errado.

---

### Task 1: Extrair `page.py` e abrir espaço para capítulos

Move o núcleo puro para fora do `diary_store.py` e acrescenta a chave `chapters`. Nenhum comportamento novo: é o alicerce que os módulos seguintes importam sem arrastar Qt junto.

**Files:**
- Create: `src/diario/page.py`
- Modify: `src/diario/diary_store.py` (remove os blocos que migram; passa a importar)
- Create: `tests/test_page.py`
- Modify: `tests/test_diary_store.py` (remove os testes puros das linhas 280-344)

**Atenção:** o que migra **não** é um intervalo contíguo de linhas. `CORRUPTED_MESSAGE` (52-55), `_Sealed` (70-74), `StateName`/`STATE_*`/`AUTOSAVE_DEBOUNCE_MS` (29-35) ficam onde estão, intercalados com o que sai. Apague por nome, não por intervalo.

**Interfaces:**
- Consumes: nada.
- Produces: `Page` (TypedDict: `date: str`, `text: str`, `highlights: list[list[int]]`, `chapters: list[Chapter]`), `Chapter` (TypedDict: `start: int`, `end: int`, `close: int | None`), `DiaryFormatError`, `today_iso() -> str`, `blank_page(date: str) -> Page`, `format_date_pt(iso_date: str) -> str`, `load_pages(payload: bytes, today: str) -> list[Page]`, `toggle_range(ranges: list[list[int]], start: int, end: int) -> list[list[int]]`.

- [ ] **Step 1: Write the failing test**

Crie `tests/test_page.py`:

```python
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
    "payload", [b"nao e json", b"{}", b'{"pages": 3}', b"\xff\xfe"]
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_page.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'diario.page'`

- [ ] **Step 3: Write the module**

Crie `src/diario/page.py`:

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_page.py -q`
Expected: PASS (13 testes)

- [ ] **Step 5: Point `diary_store.py` at the new module**

Em `src/diario/diary_store.py`, apague **por nome** os blocos que migraram: `_MONTHS_PT`, `Page`, `DiaryFormatError`, `_today_iso`, `blank_page`, `format_date_pt`, `load_pages`, `toggle_range`, e o `import datetime`.

Mantenha `import json` — `_payload` ainda chama `json.dumps`. Mantenha também `CORRUPTED_MESSAGE`, `_Sealed`, `StateName`, `STATE_*` e `AUTOSAVE_DEBOUNCE_MS`, que ficam intercalados entre os blocos que saem.

Substitua o bloco de imports por:

```python
from diario import crypto
from diario.page import (
    DiaryFormatError,
    Page,
    blank_page,
    format_date_pt,
    load_pages,
    today_iso,
    toggle_range,
)
from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
    provided,
)
```

E no `__init__`, troque `self._today = today or _today_iso()` por `self._today = today or today_iso()`.

- [ ] **Step 6: Remove os testes puros que migraram**

Em `tests/test_diary_store.py`, apague de `def _payload(pages):` (linha 280) até o fim do arquivo — todos migraram para `tests/test_page.py`. Ajuste os imports do topo para não deixar nome sem uso.

- [ ] **Step 7: Run the whole suite**

Run: `uv run ruff format . && uv run ruff check . && uv run pytest -q`
Expected: PASS, 104+ testes. A contagem sobe porque `test_page.py` acrescentou casos de `chapters`.

- [ ] **Step 8: Commit**

```bash
git add src/diario/page.py src/diario/diary_store.py tests/test_page.py tests/test_diary_store.py
git commit -m "refactor: extract page records and pure core into page.py

Chapters need Page, and search needs both; keeping the records inside the
Qt object would have forced every pure module to import PySide6."
```

---

### Task 2: `edits.py` — as marcações acompanham a edição

Enquanto só a página de hoje era escrevível o texto crescia pelo fim e os offsets nunca escorregavam. Liberar o passado (Task 5) quebraria todo destaque e todo título editado pelo meio. Este módulo é a razão de aquilo ser seguro.

**Files:**
- Create: `src/diario/edits.py`
- Create: `tests/test_edits.py`

**Interfaces:**
- Consumes: `Chapter` de `diario.page`.
- Produces: `edit_span(old: str, new: str) -> tuple[int, int, int]` devolvendo `(at, removed, inserted)`; `shift_offset(offset: int, at: int, removed: int, inserted: int) -> int`; `shift_range(r: Sequence[int], at: int, removed: int, inserted: int) -> list[int] | None`; `shift_ranges(ranges, at, removed, inserted) -> list[list[int]]`; `shift_chapters(chapters: list[Chapter], at, removed, inserted) -> list[Chapter]`.

- [ ] **Step 1: Write the failing test**

Crie `tests/test_edits.py`:

```python
from diario.edits import edit_span, shift_chapters, shift_offset, shift_ranges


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


# ---------------------------------------------------------- shift_offset


def test_offset_before_the_edit_is_untouched():
    assert shift_offset(3, at=5, removed=0, inserted=7) == 3


def test_offset_at_the_edit_point_is_untouched():
    assert shift_offset(5, at=5, removed=0, inserted=7) == 5


def test_offset_after_an_insertion_moves_right():
    assert shift_offset(10, at=5, removed=0, inserted=7) == 17


def test_offset_after_a_deletion_moves_left():
    assert shift_offset(10, at=2, removed=3, inserted=0) == 7


def test_offset_inside_the_deleted_text_collapses_to_the_edit_point():
    assert shift_offset(4, at=2, removed=5, inserted=0) == 2


# ---------------------------------------------------------- shift_ranges


def test_highlight_survives_text_inserted_before_it():
    assert shift_ranges([[5, 13]], at=0, removed=0, inserted=7) == [[12, 20]]


def test_highlight_survives_text_inserted_after_it():
    assert shift_ranges([[5, 13]], at=20, removed=0, inserted=7) == [[5, 13]]


def test_highlight_shrinks_when_part_of_it_is_deleted():
    assert shift_ranges([[5, 13]], at=8, removed=3, inserted=0) == [[5, 10]]


def test_highlight_fully_deleted_is_dropped():
    assert shift_ranges([[5, 13]], at=0, removed=20, inserted=0) == []


def test_shift_ranges_keeps_the_others():
    shifted = shift_ranges([[0, 2], [5, 13]], at=0, removed=20, inserted=0)

    assert shifted == []


# -------------------------------------------------------- shift_chapters


def test_chapter_title_travels_with_the_text_before_it():
    shifted = shift_chapters([_chapter(5, 13)], at=0, removed=0, inserted=7)

    assert shifted == [_chapter(12, 20)]


def test_chapter_close_travels_too():
    shifted = shift_chapters([_chapter(5, 13, close=40)], at=0, removed=0, inserted=7)

    assert shifted == [_chapter(12, 20, close=47)]


def test_erasing_the_title_erases_the_chapter():
    """The title is the name; without it there is no chapter left to point at."""
    assert shift_chapters([_chapter(5, 13)], at=5, removed=8, inserted=0) == []


def test_a_chapter_whose_body_was_eaten_reopens():
    """close landing on the title means the body is gone, not that it ends there."""
    shifted = shift_chapters([_chapter(5, 13, close=40)], at=13, removed=30, inserted=0)

    assert shifted == [_chapter(5, 13, close=None)]


def test_shift_chapters_does_not_mutate_its_argument():
    chapters = [_chapter(5, 13, close=40)]
    shift_chapters(chapters, at=0, removed=0, inserted=7)

    assert chapters == [_chapter(5, 13, close=40)]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_edits.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'diario.edits'`

- [ ] **Step 3: Write the module**

Crie `src/diario/edits.py`:

```python
"""Moving the marks when the text under them changes.

Highlights and chapter titles are offsets into a page's text. Writing in the
middle of a page pushes everything after the caret, and a mark that stayed put
would land on the wrong words -- so every edit is reduced to one span and the
marks are carried across it.
"""

from __future__ import annotations

from collections.abc import Sequence

from diario.page import Chapter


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
        title = shift_range(
            [chapter["start"], chapter["end"]], at, removed, inserted
        )
        if title is None:
            continue

        close = chapter["close"]
        if close is not None:
            close = shift_offset(close, at, removed, inserted)
            if close <= title[1]:
                close = None

        kept.append({"start": title[0], "end": title[1], "close": close})

    return kept
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_edits.py -q`
Expected: PASS (22 testes)

- [ ] **Step 5: Commit**

```bash
uv run ruff format . && uv run ruff check .
git add src/diario/edits.py tests/test_edits.py
git commit -m "feat: carry highlights and chapters across text edits

Editing a past page is about to become possible, and offsets that stayed
put would put every mark on the wrong words."
```

---

### Task 3: `chapters.py` — o modelo de capítulo

**Files:**
- Create: `src/diario/chapters.py`
- Create: `tests/test_chapters.py`

**Interfaces:**
- Consumes: `Page`, `Chapter` de `diario.page`.
- Produces: `ChapterRef` (NamedTuple: `date: str`, `title: str`, `start: int`, `end: int`); `title_of(page: Page, chapter: Chapter) -> str`; `chapter_extent(page: Page, index: int) -> tuple[int, int]`; `chapter_at(page: Page, offset: int) -> Chapter | None`; `unclosed_at(page: Page, offset: int) -> int | None`; `open_chapter(page: Page, start: int, end: int) -> list[Chapter]`; `close_chapter(page: Page, at: int) -> list[Chapter]`; `chapters_of(pages: Sequence[Page]) -> list[ChapterRef]`.

- [ ] **Step 1: Write the failing test**

Crie `tests/test_chapters.py`:

```python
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
#       0    5       13          27    33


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
    page = _page(chapters=[_chapter(5, 13), _chapter(30, 43)])

    assert chapter_extent(page, 0) == (5, 30)
    assert chapter_extent(page, 1) == (30, len(TEXT))


def test_an_explicit_close_ends_the_chapter_early():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert chapter_extent(page, 0) == (5, 26)


def test_a_close_past_the_next_chapter_is_limited_by_it():
    """Two chapters cannot overlap, whatever the stored close says."""
    page = _page(chapters=[_chapter(5, 13, close=50), _chapter(30, 43)])

    assert chapter_extent(page, 0) == (5, 30)


# ------------------------------------------------------------ chapter_at


def test_chapter_at_finds_the_chapter_covering_an_offset():
    page = _page(chapters=[_chapter(5, 13), _chapter(30, 43)])

    assert chapter_at(page, 20) == _chapter(5, 13)
    assert chapter_at(page, 35) == _chapter(30, 43)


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
    """"The previous chapter closed" is the next one's start, not an edit."""
    page = _page(chapters=[_chapter(5, 13)])

    assert open_chapter(page, 30, 43) == [_chapter(5, 13), _chapter(30, 43)]


def test_chapters_come_back_sorted_by_start():
    page = _page(chapters=[_chapter(30, 43)])

    assert open_chapter(page, 5, 13) == [_chapter(5, 13), _chapter(30, 43)]


def test_opening_over_an_existing_title_replaces_it():
    page = _page(chapters=[_chapter(5, 13, close=26)])

    assert open_chapter(page, 8, 20) == [_chapter(8, 20)]


def test_opening_does_not_mutate_the_page():
    page = _page(chapters=[_chapter(5, 13)])
    open_chapter(page, 30, 43)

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
        _page(chapters=[_chapter(30, 43)], date="2026-03-04"),
    ]
    refs = chapters_of(pages)

    assert [(ref.date, ref.title) for ref in refs] == [
        ("2026-03-03", "A VIAGEM"),
        ("2026-03-04", "OUTRO CAPITULO"),
    ]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_chapters.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'diario.chapters'`

- [ ] **Step 3: Write the module**

Crie `src/diario/chapters.py`:

```python
"""Chapters: a titled section of one page.

A chapter never spans two pages, because its offsets index the text of one.
Where it ends is computed rather than stored -- the next chapter's title is
the natural boundary, so "starting a chapter closes the previous one" is not
an action anything has to perform.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import NamedTuple

from diario.page import Chapter, Page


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
        chapters[index + 1]["start"]
        if index + 1 < len(chapters)
        else len(page["text"])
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

    kept = [
        chapter
        for chapter in page["chapters"]
        if chapter["end"] <= start or chapter["start"] >= end
    ]
    fresh: Chapter = {"start": start, "end": end, "close": None}

    return sorted([*kept, fresh], key=lambda chapter: chapter["start"])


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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_chapters.py -q`
Expected: PASS (21 testes)

- [ ] **Step 5: Commit**

```bash
uv run ruff format . && uv run ruff check .
git add src/diario/chapters.py tests/test_chapters.py
git commit -m "feat: add the chapter model

The title is a slice of the page's own text and the end is computed from
the next chapter, so renaming is editing and closing needs no bookkeeping."
```

---

### Task 4: `search.py` — achar e rotular

**Files:**
- Create: `src/diario/search.py`
- Create: `tests/test_search.py`

**Interfaces:**
- Consumes: `Page`, `format_date_pt` de `diario.page`; `ChapterRef`, `chapter_at`, `title_of` de `diario.chapters`.
- Produces: `Occurrence` (NamedTuple: `date: str`, `label: str`, `snippet: str`, `start: int`, `end: int`); `DEFAULT_LIMIT: int = 200`; `fold(text: str) -> str`; `snippet_around(text: str, start: int, end: int, margin: int = 30) -> str`; `find_occurrences(pages, query, limit=DEFAULT_LIMIT) -> list[Occurrence]`; `filter_chapters(refs: Sequence[ChapterRef], query: str) -> list[ChapterRef]`; `written_dates(pages) -> list[str]`.

- [ ] **Step 1: Write the failing test**

Crie `tests/test_search.py`:

```python
from diario.chapters import ChapterRef
from diario.search import (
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


# -------------------------------------------------------- find_occurrences


def test_a_word_is_found_ignoring_accent_and_case():
    pages = [_page("naquela manhã de março, quando")]
    found = find_occurrences(pages, "MARCO")

    assert len(found) == 1
    assert found[0].start == 19


def test_the_label_is_the_chapter_when_there_is_one():
    pages = [_page("Hoje A VIAGEM comecou no mar.", chapters=[_chapter(5, 13)])]

    assert find_occurrences(pages, "mar")[0].label == "A VIAGEM"


def test_the_label_is_the_date_when_there_is_no_chapter():
    pages = [_page("nada de mar aqui", date="2026-04-12")]

    assert find_occurrences(pages, "mar")[0].label == "12 de abril de 2026"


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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_search.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'diario.search'`

- [ ] **Step 3: Write the module**

Crie `src/diario/search.py`:

```python
"""Finding a passage again, and saying where it was.

Unlocked, every page's plaintext is already in memory, so searching is a walk
over a list: no I/O, no per-page decryption, no index to keep. Nothing here
builds one -- if it ever hurts, that is the moment to reconsider.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from typing import Final, NamedTuple

from diario.chapters import ChapterRef, chapter_at, title_of
from diario.page import Page, format_date_pt

SNIPPET_MARGIN: Final = 30
DEFAULT_LIMIT: Final = 200


class Occurrence(NamedTuple):
    """One place a query appears, with enough context to recognise it."""

    date: str
    label: str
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
    make every result point at the wrong place. Characters that do not fold to
    exactly one character (ß, ligatures) are therefore left alone.
    """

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
                    label=(
                        title_of(page, chapter)
                        if chapter is not None
                        else format_date_pt(page["date"])
                    ),
                    snippet=snippet_around(page["text"], at, end),
                    start=at,
                    end=end,
                )
            )
            if len(found) > limit:
                return found
            at = haystack.find(needle, end)

    return found


def filter_chapters(
    refs: Sequence[ChapterRef], query: str
) -> list[ChapterRef]:
    """The chapters whose name contains `query`; all of them when it is empty."""

    needle = fold(query.strip())

    if not needle:
        return list(refs)

    return [ref for ref in refs if needle in fold(ref.title)]


def written_dates(pages: Sequence[Page]) -> list[str]:
    """The days the calendar may light up: the ones that have a page."""

    return [page["date"] for page in pages]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_search.py -q`
Expected: PASS (17 testes)

- [ ] **Step 5: Commit**

```bash
uv run ruff format . && uv run ruff check .
git add src/diario/search.py tests/test_search.py
git commit -m "feat: add diary search with accent-insensitive matching

Folding is per-character so it cannot change the length: the offsets a
match returns index the original text."
```

---

### Task 5: O caminho de escrita — páginas passadas e marcações que acompanham

**Files:**
- Modify: `src/diario/diary_store.py` (`setTodayText`, linhas 319-331)
- Modify: `tests/test_diary_store.py` (`test_set_today_text_never_touches_past_pages` na linha 175 inverte de sentido)

**Interfaces:**
- Consumes: `edit_span`, `shift_ranges`, `shift_chapters` de `diario.edits`.
- Produces: `DiaryStore.setCurrentText(text: str)` (Slot), `DiaryStore.chaptersChanged` (Signal).

- [ ] **Step 1: Write the failing test**

Em `tests/test_diary_store.py`, **apague** `test_set_today_text_never_touches_past_pages` (linha 175) e acrescente:

O helper `_two_day_diary(tmp_path)` (linha 155) devolve um `DiaryStore` **já destrancado** em `today="2026-07-20"`, com a senha `"s"` e o arquivo em `tmp_path / "diary.enc"`. Os testes abaixo dependem disso.

```python
def test_writing_reaches_a_past_page(tmp_path, qapp):
    """A chapter begun yesterday must still take text today, on yesterday's page."""
    store = _two_day_diary(tmp_path)
    store.goPrevious()

    store.setCurrentText("reescrito ontem")

    assert store.currentText == "reescrito ontem"
    store.goNext()
    assert store.currentText != "reescrito ontem"


def test_writing_a_past_page_reaches_the_file(tmp_path, qapp):
    store = _two_day_diary(tmp_path)
    store.goPrevious()
    store.setCurrentText("reescrito ontem")
    store.finalize()

    reopened = DiaryStore(data_file=tmp_path / "diary.enc", today="2026-07-20")
    assert reopened.unlock("s") is True
    reopened.goPrevious()
    assert reopened.currentText == "reescrito ontem"


def test_a_highlight_follows_text_inserted_before_it(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.toggleHighlight(5, 13)

    store.setCurrentText("Enfim. Hoje A VIAGEM comecou")

    assert store.currentHighlights == [[12, 20]]


def test_setting_the_same_text_again_does_nothing(store):
    """The editor echoes its own assignments back; a no-op must stay a no-op."""
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM")
    store.toggleHighlight(5, 13)

    store.setCurrentText("Hoje A VIAGEM")

    assert store.currentHighlights == [[5, 13]]
```

O próprio `_two_day_diary` chama `setTodayText`; a Step 4 renomeia essa chamada junto com as outras.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_diary_store.py -q -k "past_page or follows_text or same_text_again"`
Expected: FAIL — `AttributeError: 'DiaryStore' object has no attribute 'setCurrentText'`

- [ ] **Step 3: Replace the write path**

Em `src/diario/diary_store.py`, acrescente ao bloco de imports:

```python
from diario.edits import edit_span, shift_chapters, shift_ranges
```

Declare o sinal novo junto dos outros (perto da linha 180):

```python
    chaptersChanged = Signal()
```

E substitua `setTodayText` inteiro por:

```python
    @Slot(str)
    def setCurrentText(self, text: str) -> None:
        """Write `text` into whichever page is on screen.

        Every page is writable: a chapter begun yesterday still takes text
        today, on yesterday's page. The marks are carried across the edit
        first -- writing into the middle of a page moves everything after the
        caret, and a highlight that stayed put would land on other words.
        """
        if not self._pages:
            return

        page = self._pages[self._index]
        if page["text"] == text:
            return

        at, removed, inserted = edit_span(page["text"], text)
        page["highlights"] = shift_ranges(page["highlights"], at, removed, inserted)
        page["chapters"] = shift_chapters(page["chapters"], at, removed, inserted)
        page["text"] = text

        self.highlightsChanged.emit()
        self.chaptersChanged.emit()
        self._autosave.start()
```

- [ ] **Step 4: Fix the remaining callers**

Run: `grep -rn "setTodayText" src tests`
Renomeie toda ocorrência restante para `setCurrentText` (há chamadas em `tests/test_diary_store.py` e em `tests/test_diary_page_qml.py:189`).

- [ ] **Step 5: Run the whole suite**

Run: `uv run ruff format . && uv run ruff check . && uv run pytest -q`
Expected: PASS. `test_diary_page_qml.py` ainda passa porque o `readOnly` do QML só sai na Task 9.

- [ ] **Step 6: Commit**

```bash
git add src/diario/diary_store.py tests/test_diary_store.py tests/test_diary_page_qml.py
git commit -m "feat: allow writing on any page, carrying marks across edits"
```

---

### Task 6: Os slots de capítulo

**Files:**
- Modify: `src/diario/diary_store.py`
- Modify: `tests/test_diary_store.py`

**Interfaces:**
- Consumes: `open_chapter`, `close_chapter`, `unclosed_at` de `diario.chapters`.
- Produces: `DiaryStore.currentChapterTitles` (Property `QVariantList`, notify `chaptersChanged`), `createChapter(start: int, end: int)` (Slot), `finishChapter(at: int)` (Slot), `canFinishChapter(at: int) -> bool` (Slot).

- [ ] **Step 1: Write the failing test**

Acrescente a `tests/test_diary_store.py`:

```python
def test_creating_a_chapter_exposes_its_title_range(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")

    store.createChapter(5, 13)

    assert store.currentChapterTitles == [[5, 13]]


def test_creating_a_chapter_ignores_an_empty_selection(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")

    store.createChapter(5, 5)

    assert store.currentChapterTitles == []


def test_a_second_chapter_does_not_disturb_the_first(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou. E OUTRO veio depois.")
    store.createChapter(5, 13)

    store.createChapter(25, 30)

    assert store.currentChapterTitles == [[5, 13], [25, 30]]


def test_finishing_a_chapter_stops_it_covering_what_follows(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou. E depois mais coisa.")
    store.createChapter(5, 13)

    store.finishChapter(22)

    assert store.canFinishChapter(30) is False


def test_can_finish_only_inside_an_open_chapter(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    assert store.canFinishChapter(18) is True
    assert store.canFinishChapter(2) is False


def test_chapters_survive_a_save_and_reopen(tmp_path, qapp):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path, today="2026-07-20")
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)
    store.finalize()

    reopened = DiaryStore(data_file=path, today="2026-07-20")
    reopened.unlock("segredo")

    assert reopened.currentChapterTitles == [[5, 13]]


def test_erasing_a_title_erases_the_chapter(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    store.setCurrentText("Hoje  comecou")

    assert store.currentChapterTitles == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_diary_store.py -q -k chapter`
Expected: FAIL — `AttributeError: 'DiaryStore' object has no attribute 'createChapter'`

- [ ] **Step 3: Add the property and the slots**

Import em `src/diario/diary_store.py`:

```python
from diario.chapters import close_chapter, open_chapter, unclosed_at
```

Acrescente a propriedade junto de `currentHighlights` (linha 244):

```python
    @Property("QVariantList", notify=chaptersChanged)
    def currentChapterTitles(self) -> list[list[int]]:
        """The title spans on this page, for the formatter and the sepia rule."""
        if not self._pages:
            return []
        return [[c["start"], c["end"]] for c in self._pages[self._index]["chapters"]]
```

E os slots logo abaixo de `toggleHighlight`:

```python
    @Slot(int, int)
    def createChapter(self, start: int, end: int) -> None:
        if start >= end or not self._pages:
            return

        page = self._pages[self._index]
        page["chapters"] = open_chapter(page, start, end)

        self.chaptersChanged.emit()
        self._autosave.start()

    @Slot(int)
    def finishChapter(self, at: int) -> None:
        if not self._pages:
            return

        page = self._pages[self._index]
        page["chapters"] = close_chapter(page, at)

        self.chaptersChanged.emit()
        self._autosave.start()

    @Slot(int, result=bool)
    def canFinishChapter(self, at: int) -> bool:
        """Whether the context menu's one item should be offered at `at`."""
        if not self._pages:
            return False

        return unclosed_at(self._pages[self._index], at) is not None
```

Por fim, acrescente `self.chaptersChanged.emit()` ao `_announce_reload` (linha 421) e a `goPrevious`/`goNext` (linhas 345-357), ao lado dos `highlightsChanged.emit()` que já estão lá.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_diary_store.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
uv run ruff format . && uv run ruff check .
git add src/diario/diary_store.py tests/test_diary_store.py
git commit -m "feat: expose chapter creation and finishing to QML"
```

---

### Task 7: Salto por data, busca e lista de capítulos

**Files:**
- Modify: `src/diario/diary_store.py`
- Modify: `tests/test_diary_store.py`

**Interfaces:**
- Consumes: `chapters_of` de `diario.chapters`; `DEFAULT_LIMIT`, `filter_chapters`, `find_occurrences`, `written_dates` de `diario.search`; `format_date_pt` de `diario.page`.
- Produces: `writtenDates` (Property `QVariantList`), `searchLimit` (Property `int`, constant), `goToDate(date: str) -> bool` (Slot), `findText(query: str) -> QVariantList` (Slot, dicts com `date`/`label`/`snippet`/`start`/`end`), `listChapters(query: str) -> QVariantList` (Slot, dicts com `date`/`dateLabel`/`title`/`start`/`end`), `reveal(date: str, start: int, end: int)` (Slot), `revealRequested(int, int)` (Signal).

- [ ] **Step 1: Write the failing test**

Acrescente a `tests/test_diary_store.py`:

```python
def test_go_to_date_jumps_straight_to_a_page(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    assert store.goToDate("2026-07-18") is True
    assert store.currentDate == "18 de julho de 2026"


def test_go_to_a_date_with_no_page_fails_and_stays_put(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    assert store.goToDate("2026-01-01") is False
    assert store.currentDate == "20 de julho de 2026"


def test_written_dates_lists_the_pages(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    assert store.writtenDates == ["2026-07-18", "2026-07-20"]


def test_find_text_returns_records_qml_can_read(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou no mar.")
    store.createChapter(5, 13)

    found = store.findText("mar")

    assert len(found) == 1
    assert found[0]["label"] == "A VIAGEM"
    assert found[0]["start"] == 25


def test_list_chapters_carries_the_date_written_out(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    listed = store.listChapters("")

    assert listed[0]["title"] == "A VIAGEM"
    assert listed[0]["dateLabel"] == format_date_pt(store.writtenDates[0])


def test_reveal_turns_the_page_before_asking_for_the_passage(tmp_path, qapp):
    """The page turn fades the old text out; revealing first would scroll it."""
    store = _two_day_diary(tmp_path)

    seen = []
    store.currentPageChanged.connect(lambda: seen.append("turn"))
    store.revealRequested.connect(lambda s, e: seen.append("reveal"))

    store.reveal("2026-07-18", 0, 3)

    assert seen == ["turn", "reveal"]


def test_reveal_on_a_date_with_no_page_asks_for_nothing(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    seen = []
    store.revealRequested.connect(lambda s, e: seen.append("reveal"))

    store.reveal("2026-01-01", 0, 3)

    assert seen == []
```

Acrescente `format_date_pt` aos imports do arquivo de teste (`from diario.page import format_date_pt`).

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_diary_store.py -q -k "go_to_date or written_dates or find_text or list_chapters or reveal"`
Expected: FAIL — `AttributeError: 'DiaryStore' object has no attribute 'goToDate'`

- [ ] **Step 3: Add the navigation surface**

Imports em `src/diario/diary_store.py`:

```python
from diario.chapters import chapters_of, close_chapter, open_chapter, unclosed_at
from diario.search import (
    DEFAULT_LIMIT,
    filter_chapters,
    find_occurrences,
    written_dates,
)
```

Sinal novo, junto dos outros:

```python
    revealRequested = Signal(int, int)
```

Propriedades, junto de `currentChapterTitles`:

```python
    @Property("QVariantList", notify=pageCountChanged)
    def writtenDates(self) -> list[str]:
        return written_dates(self._pages)

    @Property(int, constant=True)
    def searchLimit(self) -> int:
        return DEFAULT_LIMIT
```

E os slots, logo abaixo de `goNext`:

```python
    @Slot(str, result=bool)
    def goToDate(self, date: str) -> bool:
        """Jump to `date`'s page. False when no page was ever written that day."""
        index = next(
            (i for i, page in enumerate(self._pages) if page["date"] == date), None
        )
        if index is None:
            return False

        if index != self._index:
            self._index = index
            self.currentPageChanged.emit()
            self.highlightsChanged.emit()
            self.chaptersChanged.emit()

        return True

    @Slot(str, result="QVariantList")
    def findText(self, query: str) -> list[dict[str, object]]:
        """Every place `query` appears, as records QML can bind to directly."""
        return [
            occurrence._asdict()
            for occurrence in find_occurrences(self._pages, query)
        ]

    @Slot(str, result="QVariantList")
    def listChapters(self, query: str) -> list[dict[str, object]]:
        matched = filter_chapters(chapters_of(self._pages), query)

        return [
            {
                "date": ref.date,
                "dateLabel": format_date_pt(ref.date),
                "title": ref.title,
                "start": ref.start,
                "end": ref.end,
            }
            for ref in matched
        ]

    @Slot(str, int, int)
    def reveal(self, date: str, start: int, end: int) -> None:
        """Go to `date` and ask the page to show [start, end).

        The order is the point: `goToDate` fires `currentPageChanged`, whose
        first 100ms fade out the *old* text. Asking for the passage before
        that would scroll a page that is about to be replaced.
        """
        if self.goToDate(date):
            self.revealRequested.emit(start, end)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_diary_store.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
uv run ruff format . && uv run ruff check .
git add src/diario/diary_store.py tests/test_diary_store.py
git commit -m "feat: add date jumping, text search and the chapter listing"
```

---

### Task 8: `chapter_format.py` — o título maior

**Files:**
- Create: `src/diario/chapter_format.py`
- Create: `tests/test_chapter_format.py`
- Modify: `src/diario/main.py` (import que registra o `@QmlElement`)
- Modify: `tests/test_diary_page_qml.py` (mesmo import)

**Interfaces:**
- Consumes: nada dos módulos anteriores.
- Produces: `block_spans(ranges, block_start: int, block_length: int) -> list[tuple[int, int]]` devolvendo pares `(offset no bloco, comprimento)`; `TITLE_SCALE: float = 1.35`; `ChapterFormatter` (QML: propriedades `document`, `ranges`, `baseSize`).

**Nota técnica verificada:** `QTextCharFormat.setProperty(QTextFormat.Property.FontPixelSize, n)` muda só o corpo — `fontFamilies()` continua `None`, então a Tangerine Bold do editor é herdada. Usar `setFont(QFont())` **quebraria** a fonte do diário.

- [ ] **Step 1: Write the failing test**

Crie `tests/test_chapter_format.py`:

```python
from PySide6.QtGui import QFont, QTextDocument

from diario.chapter_format import TITLE_SCALE, ChapterFormatter, block_spans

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_chapter_format.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'diario.chapter_format'`

- [ ] **Step 3: Write the module**

Crie `src/diario/chapter_format.py`:

```python
"""Drawing chapter titles bigger, without putting the size in the document.

The title spans live in the store, saved with the page, exactly as the
highlight ranges do. A `QSyntaxHighlighter` is how Qt applies formatting that
is *not* part of the document: typing right after a title does not inherit the
larger body, and reassigning the editor's text on a page turn loses nothing.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from PySide6.QtCore import Property, Signal
from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QTextFormat
from PySide6.QtQml import QmlElement
from PySide6.QtQuick import QQuickTextDocument

from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
)

Ranges = Sequence[Sequence[int]]

TITLE_SCALE: Final = 1.35
DEFAULT_BASE_SIZE: Final = 38


def block_spans(
    ranges: Ranges, block_start: int, block_length: int
) -> list[tuple[int, int]]:
    """`ranges` clipped to one block, as the (offset, length) pairs setFormat wants.

    The store keeps offsets into the whole page; a highlighter is handed one
    block at a time and numbers everything from that block's own start.
    """

    block_end = block_start + block_length
    spans = []

    for start, end in ranges:
        low = max(start, block_start)
        high = min(end, block_end)
        if low < high:
            spans.append((low - block_start, high - low))

    return spans


@QmlElement
class ChapterFormatter(QSyntaxHighlighter):
    rangesChanged = Signal()
    baseSizeChanged = Signal()
    documentChanged = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._quick_doc: QQuickTextDocument | None = None
        self._ranges: list[tuple[int, int]] = []
        self._base_size = DEFAULT_BASE_SIZE

    @Property(QQuickTextDocument, notify=documentChanged)
    def document(self) -> QQuickTextDocument | None:
        return self._quick_doc

    @document.setter
    def document(self, quick_doc: QQuickTextDocument | None) -> None:
        self._quick_doc = quick_doc
        self.setDocument(None if quick_doc is None else quick_doc.textDocument())
        self.documentChanged.emit()

    @Property("QVariantList", notify=rangesChanged)
    def ranges(self) -> list[list[int]]:
        return [list(r) for r in self._ranges]

    @ranges.setter
    def ranges(self, value: Ranges) -> None:
        self._ranges = [(int(r[0]), int(r[1])) for r in value]
        self.rangesChanged.emit()
        self.rehighlight()

    @Property(int, notify=baseSizeChanged)
    def baseSize(self) -> int:
        """The handwriting size the title is scaled from, so Ctrl+/- reaches it."""
        return self._base_size

    @baseSize.setter
    def baseSize(self, value: int) -> None:
        value = int(value)
        if value == self._base_size:
            return

        self._base_size = value
        self.baseSizeChanged.emit()
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        if not self._ranges:
            return

        # Only the pixel size, never a whole QFont: setting a QFont would carry
        # its family and weight too, and quietly replace the diary's Tangerine
        # Bold with the platform default.
        title = QTextCharFormat()
        title.setProperty(
            QTextFormat.Property.FontPixelSize,
            round(self._base_size * TITLE_SCALE),
        )

        block_start = self.currentBlock().position()
        for offset, length in block_spans(self._ranges, block_start, len(text)):
            self.setFormat(offset, length, title)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_chapter_format.py -q`
Expected: PASS (11 testes)

- [ ] **Step 5: Register the element at import time**

Em `src/diario/main.py`, junto do import do `HighlightMarker` (linha 18):

```python
from diario.chapter_format import ChapterFormatter  # noqa: F401
```

Em `tests/test_diary_page_qml.py`, junto do mesmo import (linha 28):

```python
from diario.chapter_format import ChapterFormatter  # noqa: F401
```

Atualize o comentário acima de ambos para mencionar os dois elementos.

- [ ] **Step 6: Regenerate the QML type descriptions**

Run: `uv run python tools/gen_qmltypes.py`
Expected: `tools/qmltypes/Diario/` passa a descrever `ChapterFormatter`, `chaptersChanged`, `currentChapterTitles`, `goToDate`, `findText`, `listChapters`, `reveal`, `writtenDates` e `searchLimit`.

- [ ] **Step 7: Commit**

```bash
uv run ruff format . && uv run ruff check . && uv run pytest -q
git add src/diario/chapter_format.py tests/test_chapter_format.py src/diario/main.py tests/test_diary_page_qml.py tools/qmltypes
git commit -m "feat: render chapter titles larger with a syntax highlighter

Only FontPixelSize is set, so the format never replaces the editor's
Tangerine Bold with the platform default."
```

---

### Task 9: A página — escrita livre, título desenhado, e o salto que rola até o trecho

**Files:**
- Modify: `src/diario/qml/DiaryPage.qml` (linhas 112, 123-124, 130-139, 151-169, 228-235)
- Modify: `tests/test_diary_page_qml.py`

**Interfaces:**
- Consumes: `DiaryStore.setCurrentText`, `DiaryStore.currentChapterTitles`, `DiaryStore.revealRequested`; `ChapterFormatter` do módulo QML `Diario`.
- Produces: `DiaryPage.pendingReveal` (property var) e `DiaryPage.applyReveal()`, usados pelo `turnAnim`.

- [ ] **Step 1: Write the failing test**

Acrescente a `tests/test_diary_page_qml.py`:

```python
def test_past_pages_are_writable(tmp_path, ui):
    """Feature 3: a chapter begun yesterday still takes text today."""
    path = _written_diary(tmp_path, "página do passado", today="2026-07-18")
    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)

    store.unlock("segredo")
    store.goPrevious()
    _spin()

    editor = _find_editor(root)
    assert editor.property("readOnly") is False

    editor.setProperty("text", "reescrito hoje")
    assert store.currentText == "reescrito hoje"


def test_a_chapter_title_is_drawn_taller_than_the_body(tmp_path, ui):
    """A pixel check: the formatting can pass every property test and not show."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou naquela manha de marco")
    _spin()

    editor = _find_editor(root)
    before = editor.property("contentHeight")

    store.createChapter(5, 13)
    _spin()

    assert editor.property("contentHeight") > before


def test_revealing_a_passage_selects_it_after_the_page_turn(tmp_path, ui):
    path = _written_diary(tmp_path, "naquela manha de marco", today="2026-07-18")
    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")

    store.reveal("2026-07-18", 16, 21)
    editor = _find_editor(root)
    assert _until(lambda: editor.property("selectedText") == "marco")


def test_revealing_on_the_page_already_shown_still_selects(tmp_path, ui):
    """No page turn fires, so the pending reveal has to be applied directly."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("naquela manha de marco")
    _spin()

    store.reveal(store.writtenDates[0], 16, 21)
    editor = _find_editor(root)
    assert _until(lambda: editor.property("selectedText") == "marco")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_diary_page_qml.py -q -k "past_pages_are_writable or taller_than or reveal"`
Expected: FAIL — `readOnly` ainda é `True` na página passada.

- [ ] **Step 3: Free the editor and wire the title**

Em `src/diario/qml/DiaryPage.qml`:

Apague a linha 112 (`readOnly: !DiaryStore.currentIsToday`).

Troque o `onTextChanged` (linhas 123-124) por:

```qml
                    onTextChanged: if (editor.text !== editor.syncedText)
                                       DiaryStore.setCurrentText(editor.text)
```

Logo abaixo do `HighlightMarker` existente (que termina na linha 139), acrescente os dois novos filhos do `TextArea`:

```qml
                    // The chapter titles' sepia rule: the same marker the
                    // Ctrl+M underline uses, pointed at the title spans. The
                    // pen is proportional to line height, so a title's rule
                    // comes out heavier on its own.
                    HighlightMarker {
                        z: -1
                        x: editor.leftPadding
                        y: editor.topPadding + flick.contentY
                        width: editor.width - editor.leftPadding - editor.rightPadding
                        height: Math.min(flick.height, Math.max(editor.contentHeight, 1))
                        documentY: flick.contentY
                        document: editor.textDocument
                        ranges: DiaryStore.currentChapterTitles
                    }

                    // Formatting that never enters the document: see
                    // chapter_format.py.
                    ChapterFormatter {
                        document: editor.textDocument
                        ranges: DiaryStore.currentChapterTitles
                        baseSize: root.fontSize
                    }
```

- [ ] **Step 4: Add the pending reveal**

Ainda em `DiaryPage.qml`, junto das propriedades do topo (perto da linha 22):

```qml
    // A passage the panel asked for, held until the page turn has swapped the
    // text: revealing sooner would scroll the page that is fading out.
    property var pendingReveal: null
```

Troque o `ScriptAction` do `turnAnim` (linha 161) por:

```qml
        ScriptAction {
            script: {
                editor.showStoreText()
                root.applyReveal()
            }
        }
```

E acrescente ao final do `Item` raiz:

```qml
    function applyReveal() {
        if (root.pendingReveal === null)
            return

        const start = root.pendingReveal[0]
        const end = root.pendingReveal[1]
        root.pendingReveal = null

        editor.select(start, end)
        editor.forceActiveFocus()
        flick.contentY = Math.max(0, editor.positionToRectangle(start).y
                                     - flick.height / 3)
    }
```

No bloco `Connections` de `DiaryStore` (linha 171), acrescente:

```qml
        // A reveal onto the page already on screen turns nothing, so no
        // animation will come along to apply it.
        function onRevealRequested(start, end) {
            root.pendingReveal = [start, end]
            if (!turnAnim.running)
                root.applyReveal()
        }
```

- [ ] **Step 5: Fix the arrow-key guard**

As setas dependiam de `editor.readOnly`, que não existe mais. Nas linhas 228 e 235, troque `(editor.readOnly || !editor.activeFocus)` por `!editor.activeFocus` nos dois `Shortcut`.

- [ ] **Step 6: Run the tests**

Run: `uv run pytest tests/test_diary_page_qml.py -q`
Expected: PASS. Se `test_visiting_a_past_page_does_not_clobber_today` falhar, o `syncedText` foi mexido — ele tem de continuar como está.

- [ ] **Step 7: Commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run pytest -q
git add src/diario/qml/DiaryPage.qml tests/test_diary_page_qml.py
git commit -m "feat: write on any page, draw chapter titles, reveal a passage"
```

---

### Task 10: A barra de seleção e o menu de contexto

**Files:**
- Create: `src/diario/qml/SelectionActions.qml`
- Modify: `src/diario/qml/DiaryPage.qml`
- Modify: `src/diario/qml/qmldir`

**Interfaces:**
- Consumes: `DiaryStore.toggleHighlight`, `DiaryStore.createChapter`, `DiaryStore.finishChapter`, `DiaryStore.canFinishChapter`.
- Produces: `SelectionActions` com os sinais `markRequested()` e `chapterRequested()`.

- [ ] **Step 1: Write the component**

Crie `src/diario/qml/SelectionActions.qml`:

```qml
import QtQuick

// The two things a selected passage can become, offered where the eye already
// is. Not at the foot of the page: that is where the rods are, and they close
// and lock the diary.
Item {
    id: root

    signal markRequested()
    signal chapterRequested()

    implicitWidth: options.width + 24
    implicitHeight: options.height + 12

    Rectangle {
        anchors.fill: parent
        color: Theme.paper
        border.color: Theme.inkFaint
        border.width: 1
        radius: 4
    }

    Row {
        id: options

        anchors.centerIn: parent
        spacing: 16

        Text {
            text: "Marcar"
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink

            Accessible.role: Accessible.Button
            Accessible.name: "Marcar o trecho selecionado"
            Accessible.onPressAction: root.markRequested()

            HoverHandler { id: markHover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.markRequested() }

            opacity: markHover.hovered ? 1 : 0.75
            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        Rectangle {
            width: 1
            height: parent.height
            color: Theme.inkFaint
        }

        Text {
            text: "Criar Capítulo"
            textFormat: Text.PlainText
            font.pixelSize: Theme.fieldSize
            color: Theme.ink

            Accessible.role: Accessible.Button
            Accessible.name: "Criar um capítulo com o trecho selecionado"
            Accessible.onPressAction: root.chapterRequested()

            HoverHandler { id: chapterHover; cursorShape: Qt.PointingHandCursor }
            TapHandler { onTapped: root.chapterRequested() }

            opacity: chapterHover.hovered ? 1 : 0.75
            Behavior on opacity { NumberAnimation { duration: 120 } }
        }
    }
}
```

- [ ] **Step 2: Register it**

Acrescente a `src/diario/qml/qmldir`:

```
SelectionActions 1.0 SelectionActions.qml
```

- [ ] **Step 3: Mount it inside the flickable**

Em `src/diario/qml/DiaryPage.qml`, dentro do `Flickable` e **depois** do `TextArea.flickable` (isto é, como irmão dele dentro do `Flickable`), acrescente:

```qml
                // Follows the end of the selection, kept inside the visible
                // strip so a selection near the bottom does not push it out.
                SelectionActions {
                    id: actions

                    readonly property rect caret: editor.positionToRectangle(
                                                      editor.selectionEnd)

                    visible: !root.closing
                             && editor.selectionStart < editor.selectionEnd
                    x: Math.max(0, Math.min(flick.width - actions.width,
                                            actions.caret.x - actions.width / 2))
                    y: Math.min(actions.caret.y + actions.caret.height + 6,
                                flick.contentY + flick.height - actions.height)

                    onMarkRequested: DiaryStore.toggleHighlight(
                                         editor.selectionStart, editor.selectionEnd)
                    onChapterRequested: DiaryStore.createChapter(
                                            editor.selectionStart, editor.selectionEnd)
                }
```

- [ ] **Step 4: Add the context menu**

Ainda em `DiaryPage.qml`, dentro do `TextArea` (como filho do `editor`):

```qml
                    // One item, because one is all the page has to offer here.
                    Menu {
                        id: pageMenu

                        MenuItem {
                            text: "Finalizar Capítulo"
                            enabled: DiaryStore.canFinishChapter(editor.cursorPosition)

                            onTriggered: DiaryStore.finishChapter(editor.cursorPosition)
                        }
                    }

                    TapHandler {
                        acceptedButtons: Qt.RightButton

                        onTapped: (event) => {
                            editor.cursorPosition = editor.positionAt(event.position.x,
                                                                      event.position.y)
                            pageMenu.popup()
                        }
                    }
```

`Menu` e `MenuItem` vêm do `QtQuick.Controls.Basic`, que o arquivo já importa na linha 4.

- [ ] **Step 5: Test it**

Acrescente a `tests/test_diary_page_qml.py`:

```python
def _find_selection_actions(root):
    return _find(
        root,
        lambda child: "SelectionActions" in child.metaObject().className(),
    )


def test_the_selection_bar_appears_only_with_a_selection(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    editor = _find_editor(root)
    actions = _find_selection_actions(root)
    assert actions is not None, "the selection bar was never created"
    assert actions.property("visible") is False

    editor.select(5, 13)
    assert _until(lambda: actions.property("visible") is True)


def test_the_selection_bar_creates_a_chapter(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    _find_editor(root).select(5, 13)
    actions = _find_selection_actions(root)
    QMetaObject.invokeMethod(actions, "chapterRequested")

    assert store.currentChapterTitles == [[5, 13]]
```

Run: `uv run pytest tests/test_diary_page_qml.py -q -k selection`
Expected: PASS

- [ ] **Step 6: Commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run pytest -q
git add src/diario/qml/SelectionActions.qml src/diario/qml/qmldir src/diario/qml/DiaryPage.qml tests/test_diary_page_qml.py
git commit -m "feat: offer marking and chapter creation under the selection"
```

---

### Task 11: O pergaminho lateral e a lista de resultados

**Files:**
- Create: `src/diario/qml/ResultList.qml`
- Create: `src/diario/qml/FilterScroll.qml`
- Modify: `src/diario/qml/DiaryPage.qml`
- Modify: `src/diario/qml/qmldir`

**Interfaces:**
- Consumes: `Parchment`, `Theme`.
- Produces: `ResultList` (propriedades `model`, `footerText`; sinal `activated(var item)`); `FilterScroll` (propriedades `open`, `view`; funções `toggle()`, `close()`; sinal `picked()`).

- [ ] **Step 1: Write the result list**

Crie `src/diario/qml/ResultList.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick

// A scrollable column of "name, rule, and a quieter line under it". Both the
// word search and the chapter list are that shape, so both use this.
ListView {
    id: root

    // Shown after the last row when the search stopped short of the truth.
    property string footerText: ""

    clip: true
    spacing: 14
    boundsBehavior: Flickable.StopAtBounds

    signal activated(var item)

    delegate: Column {
        id: row

        required property var modelData

        width: root.width
        spacing: 4

        Text {
            width: parent.width
            text: row.modelData.label !== undefined ? row.modelData.label
                                                    : row.modelData.title
            textFormat: Text.PlainText
            elide: Text.ElideRight
            font: Theme.subtitleFont
            color: Theme.ink
            opacity: hover.hovered ? 1 : 0.85

            Behavior on opacity { NumberAnimation { duration: 120 } }
        }

        Rectangle {
            width: parent.width
            height: 1
            color: Theme.inkFaint
        }

        Text {
            width: parent.width
            visible: row.secondary !== ""
            text: row.secondary
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        readonly property string secondary: row.modelData.snippet !== undefined
                                            ? row.modelData.snippet
                                            : (row.modelData.dateLabel !== undefined
                                               ? row.modelData.dateLabel : "")

        HoverHandler { id: hover; cursorShape: Qt.PointingHandCursor }
        TapHandler { onTapped: root.activated(row.modelData) }

        Accessible.role: Accessible.Link
        Accessible.name: row.modelData.label !== undefined ? row.modelData.label
                                                           : row.modelData.title
        Accessible.onPressAction: root.activated(row.modelData)
    }

    footer: Text {
        width: root.width
        visible: root.footerText !== ""
        topPadding: root.footerText !== "" ? 12 : 0
        text: root.footerText
        textFormat: Text.PlainText
        horizontalAlignment: Text.AlignHCenter
        font.pixelSize: Theme.fineSize
        color: Theme.inkMuted
    }
}
```

- [ ] **Step 2: Write the sliding scroll**

Crie `src/diario/qml/FilterScroll.qml`:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

// The search panel: the same parchment as the password screen, lying on its
// side and coming out of the left edge of the desk.
Parchment {
    id: root

    property bool open: false

    // 0 Data, 1 Palavras, 2 Capítulos.
    property int view: 0

    readonly property var viewNames: ["Data", "Palavras", "Capítulos"]

    // Something in the panel was chosen; the page below decides what that means.
    signal picked()

    horizontal: true

    // The rods here are inert. On the diary page they close and lock the
    // diary, and one affordance must not mean two things.
    closable: false

    // Open, the left rod stays half off the screen: that is what makes the
    // panel read as coming out of the edge rather than floating near it.
    x: root.open ? -root.rollerSize / 2 : -root.width
    visible: root.x > -root.width

    Behavior on x {
        NumberAnimation { duration: 320; easing.type: Easing.OutQuad }
    }

    function toggle() {
        root.open = !root.open
    }

    function close() {
        root.open = false
    }

    function step(delta) {
        root.view = (root.view + delta + root.viewNames.length)
                    % root.viewNames.length
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 14

        Row {
            id: header

            Layout.alignment: Qt.AlignHCenter
            spacing: 14

            Repeater {
                model: root.viewNames

                Column {
                    id: tab

                    required property int index
                    required property string modelData

                    spacing: 3

                    Text {
                        text: tab.modelData
                        textFormat: Text.PlainText
                        font: Theme.subtitleFont
                        color: Theme.ink
                        opacity: tab.index === root.view ? 1
                                                         : (tabHover.hovered ? 0.8 : 0.5)

                        Behavior on opacity { NumberAnimation { duration: 120 } }
                    }

                    Rectangle {
                        width: parent.width
                        height: 1
                        color: Theme.ink
                        opacity: tab.index === root.view ? 0.8 : 0
                    }

                    HoverHandler { id: tabHover; cursorShape: Qt.PointingHandCursor }
                    TapHandler { onTapped: root.view = tab.index }

                    Accessible.role: Accessible.PageTab
                    Accessible.name: tab.modelData
                    Accessible.onPressAction: root.view = tab.index
                }
            }
        }

        StackLayout {
            // A StackLayout, not a Loader: switching tabs must not throw away
            // what was already typed in the other one.
            currentIndex: root.view

            Layout.fillWidth: true
            Layout.fillHeight: true

            CalendarPane {
                onPicked: root.picked()
            }

            SearchPane {
                onPicked: root.picked()
            }

            ChapterPane {
                onPicked: root.picked()
            }
        }
    }
}
```

- [ ] **Step 3: Register both**

Acrescente a `src/diario/qml/qmldir`:

```
ResultList 1.0 ResultList.qml
FilterScroll 1.0 FilterScroll.qml
CalendarPane 1.0 CalendarPane.qml
SearchPane 1.0 SearchPane.qml
ChapterPane 1.0 ChapterPane.qml
```

`CalendarPane`, `SearchPane` e `ChapterPane` chegam nas Tasks 12 e 13; registrar agora evita voltar ao arquivo.

- [ ] **Step 4: Create placeholder panes so the tree loads**

Para que a Task 11 termine executável, crie os três com o mínimo, a serem preenchidos a seguir:

`src/diario/qml/CalendarPane.qml`, `src/diario/qml/SearchPane.qml`, `src/diario/qml/ChapterPane.qml`, cada um com:

```qml
import QtQuick

Item {
    signal picked()
}
```

- [ ] **Step 5: Mount the panel and resolve the shortcut conflicts**

Em `src/diario/qml/DiaryPage.qml`, acrescente depois do `Parchment` principal (isto é, como irmão dele, para ficar por cima):

```qml
    FilterScroll {
        id: filters

        anchors.verticalCenter: parent.verticalCenter
        height: parent.height * 0.8
        width: Math.min(parent.width * 0.44, 480)

        onPicked: filters.close()
    }

    Shortcut {
        sequence: "Ctrl+P"
        enabled: !root.closing
        onActivated: filters.toggle()
    }
```

Agora ajuste os atalhos que passam a disputar tecla:

- `Escape` (linha 238) vira:

```qml
    Shortcut {
        sequence: "Escape"
        enabled: filters.open || editor.activeFocus
        onActivated: {
            if (filters.open)
                filters.close()
            else
                root.forceActiveFocus()
        }
    }
```

- `Left` e `Right` (linhas 226-236) trocam de dono com o painel aberto:

```qml
    Shortcut {
        sequence: "Left"
        enabled: !root.closing && !editor.activeFocus
        onActivated: filters.open ? filters.step(-1) : DiaryStore.goPrevious()
    }

    Shortcut {
        sequence: "Right"
        enabled: !root.closing && !editor.activeFocus
        onActivated: filters.open ? filters.step(1) : DiaryStore.goNext()
    }
```

- `Ctrl+M` (linha 196) ganha `&& !filters.open` no `enabled`.
- As duas `EdgeZone` (linhas 210 e 219) ganham `&& !filters.open` no `enabled` — a da esquerda estaria debaixo do painel.

- [ ] **Step 6: Write the test**

Acrescente a `tests/test_diary_page_qml.py`:

```python
def _find_filters(root):
    return _find(root, _has_property("viewNames"))


def test_ctrl_p_opens_and_closes_the_panel(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    filters = _find_filters(root)
    assert filters is not None, "the filter panel was never created"
    assert filters.property("open") is False

    shortcut = _find_shortcut(root, "Ctrl+P")
    assert shortcut is not None, "Ctrl+P is not bound"
    QMetaObject.invokeMethod(filters, "toggle")

    assert _until(lambda: filters.property("open") is True)
    assert _until(lambda: filters.property("x") > -filters.property("width"))


def test_the_open_panel_takes_the_arrow_keys_from_the_pages(tmp_path, ui):
    store = DiaryStore(data_file=_two_day_diary_path(tmp_path), today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")
    _spin()

    filters = _find_filters(root)
    QMetaObject.invokeMethod(filters, "toggle")
    _spin()

    was = store.currentIndex
    QMetaObject.invokeMethod(filters, "step", Q_ARG(int, 1))

    assert filters.property("view") == 1
    assert store.currentIndex == was
```

Acrescente ao topo do arquivo o import `Q_ARG` (`from PySide6.QtCore import Q_ARG`) e o helper:

```python
def _two_day_diary_path(tmp_path):
    """A sealed diary with a past page and today's, unlocked with "segredo"."""
    path = tmp_path / "diary.enc"
    first = DiaryStore(data_file=path, today="2026-07-18")
    first.createPassword("segredo")
    first.setCurrentText("página do passado")
    first.finalize()

    second = DiaryStore(data_file=path, today="2026-07-20")
    second.unlock("segredo")
    second.setCurrentText("página de hoje")
    second.finalize()
    return path
```

Run: `uv run pytest tests/test_diary_page_qml.py -q -k "panel or arrow_keys"`
Expected: PASS

- [ ] **Step 7: Commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run pytest -q
git add src/diario/qml tests/test_diary_page_qml.py
git commit -m "feat: add the Ctrl+P filter scroll sliding from the left edge"
```

---

### Task 12: A vista de calendário

**Files:**
- Modify: `src/diario/qml/CalendarPane.qml` (substitui o placeholder da Task 11)

**Interfaces:**
- Consumes: `DiaryStore.writtenDates`, `DiaryStore.goToDate`, `MonthGrid` e `DayOfWeekRow` de `QtQuick.Controls.Basic`.
- Produces: `CalendarPane` com o sinal `picked()`.

- [ ] **Step 1: Write the pane**

Substitua `src/diario/qml/CalendarPane.qml` por:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Diario

// The month, with the days that were written on standing out. A day with no
// page is inert: it does not exist as a page, and offering it would promise
// something the diary cannot give.
Item {
    id: root

    signal picked()

    property int shownYear: new Date().getFullYear()
    property int shownMonth: new Date().getMonth()

    readonly property var writtenSet: {
        // A set built once per change, rather than a linear scan in each of
        // the 42 cells the grid lays out.
        const set = ({})
        for (const date of DiaryStore.writtenDates)
            set[date] = true
        return set
    }

    // Local getters, not toISOString(): that converts to UTC first and would
    // name the wrong day for anyone west of Greenwich.
    function isoOf(date) {
        const month = String(date.getMonth() + 1).padStart(2, "0")
        const day = String(date.getDate()).padStart(2, "0")
        return `${date.getFullYear()}-${month}-${day}`
    }

    function stepMonth(delta) {
        const moved = new Date(root.shownYear, root.shownMonth + delta, 1)
        root.shownYear = moved.getFullYear()
        root.shownMonth = moved.getMonth()
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        RowLayout {
            Layout.fillWidth: true

            Text {
                text: "‹"
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
                opacity: backHover.hovered ? 1 : 0.6

                Accessible.role: Accessible.Button
                Accessible.name: "Mês anterior"
                Accessible.onPressAction: root.stepMonth(-1)

                HoverHandler { id: backHover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.stepMonth(-1) }
            }

            Text {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignHCenter
                text: Qt.locale("pt_BR").standaloneMonthName(root.shownMonth)
                      + " " + root.shownYear
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
            }

            Text {
                text: "›"
                textFormat: Text.PlainText
                font: Theme.subtitleFont
                color: Theme.ink
                opacity: forwardHover.hovered ? 1 : 0.6

                Accessible.role: Accessible.Button
                Accessible.name: "Próximo mês"
                Accessible.onPressAction: root.stepMonth(1)

                HoverHandler { id: forwardHover; cursorShape: Qt.PointingHandCursor }
                TapHandler { onTapped: root.stepMonth(1) }
            }
        }

        DayOfWeekRow {
            Layout.fillWidth: true
            locale: Qt.locale("pt_BR")

            delegate: Text {
                required property string shortName

                horizontalAlignment: Text.AlignHCenter
                text: shortName
                textFormat: Text.PlainText
                font.pixelSize: Theme.noticeSize
                color: Theme.inkMuted
            }
        }

        MonthGrid {
            id: grid

            Layout.fillWidth: true
            Layout.fillHeight: true

            month: root.shownMonth
            year: root.shownYear
            locale: Qt.locale("pt_BR")

            delegate: Item {
                id: cell

                required property var model

                readonly property string iso: root.isoOf(cell.model.date)
                readonly property bool inMonth: cell.model.month === grid.month
                readonly property bool written: cell.inMonth
                                                && root.writtenSet[cell.iso] === true

                Rectangle {
                    anchors.centerIn: parent
                    width: Math.min(cell.width, cell.height)
                    height: width
                    radius: width / 2
                    color: "transparent"
                    border.color: Theme.gold
                    border.width: 1
                    visible: cell.inMonth && cell.model.today
                }

                Text {
                    anchors.centerIn: parent
                    text: cell.model.day
                    textFormat: Text.PlainText
                    font.pixelSize: Theme.fieldSize
                    color: cell.written ? Theme.ink : Theme.inkFaint
                    opacity: cell.inMonth ? (cell.written && dayHover.hovered ? 1 : 0.9)
                                          : 0
                }

                HoverHandler {
                    id: dayHover

                    enabled: cell.written
                    cursorShape: Qt.PointingHandCursor
                }

                TapHandler {
                    enabled: cell.written

                    onTapped: {
                        DiaryStore.goToDate(cell.iso)
                        root.picked()
                    }
                }

                Accessible.role: Accessible.Button
                Accessible.ignored: !cell.written
                Accessible.name: cell.model.day + " — ir para esta página"
                Accessible.onPressAction: {
                    DiaryStore.goToDate(cell.iso)
                    root.picked()
                }
            }
        }
    }
}
```

- [ ] **Step 2: Write the test**

Acrescente a `tests/test_diary_page_qml.py`:

```python
def _find_calendar(root):
    return _find(root, _has_property("writtenSet"))


def test_the_calendar_knows_which_days_were_written(tmp_path, ui):
    store = DiaryStore(data_file=_two_day_diary_path(tmp_path), today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")
    _spin()

    calendar = _find_calendar(root)
    assert calendar is not None, "the calendar pane was never created"
    written = calendar.property("writtenSet")

    assert written.get("2026-07-18") is True
    assert written.get("2026-07-19") is None
```

Run: `uv run pytest tests/test_diary_page_qml.py -q -k calendar`
Expected: PASS

- [ ] **Step 3: Commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run pytest -q
git add src/diario/qml/CalendarPane.qml tests/test_diary_page_qml.py
git commit -m "feat: add the calendar view, lighting only the written days"
```

---

### Task 13: As vistas de palavras e de capítulos

**Files:**
- Modify: `src/diario/qml/SearchPane.qml` (substitui o placeholder)
- Modify: `src/diario/qml/ChapterPane.qml` (substitui o placeholder)

**Interfaces:**
- Consumes: `DiaryStore.findText`, `DiaryStore.listChapters`, `DiaryStore.reveal`, `DiaryStore.searchLimit`; `ResultList`; `InkField`.
- Produces: `SearchPane` e `ChapterPane`, ambos com o sinal `picked()`.

- [ ] **Step 1: Write the word search**

Substitua `src/diario/qml/SearchPane.qml` por:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Diario

Item {
    id: root

    signal picked()

    property var results: []

    readonly property bool truncated: root.results.length > DiaryStore.searchLimit

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        InkField {
            id: query

            Layout.alignment: Qt.AlignHCenter

            echoMode: TextInput.Normal
            placeholderText: "buscar palavra"
            placeholderTextColor: Theme.inkFaint

            // Searching walks every page's text. It is milliseconds, but not
            // on every keystroke.
            onTextChanged: debounce.restart()
        }

        Text {
            Layout.fillWidth: true

            visible: root.results.length > 0
            text: "Encontrado em:"
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        Text {
            Layout.fillWidth: true

            visible: query.text.trim() !== "" && root.results.length === 0
            horizontalAlignment: Text.AlignHCenter
            text: "Nada encontrado"
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        ResultList {
            Layout.fillWidth: true
            Layout.fillHeight: true

            model: root.truncated ? root.results.slice(0, DiaryStore.searchLimit)
                                  : root.results
            footerText: root.truncated ? "há mais ocorrências" : ""

            onActivated: (item) => {
                DiaryStore.reveal(item.date, item.start, item.end)
                root.picked()
            }
        }
    }

    Timer {
        id: debounce

        interval: 150

        onTriggered: root.results = DiaryStore.findText(query.text)
    }
}
```

- [ ] **Step 2: Write the chapter list**

Substitua `src/diario/qml/ChapterPane.qml` por:

```qml
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Diario

Item {
    id: root

    signal picked()

    property var chapters: []

    // The list opens showing everything, which is the point of having it.
    Component.onCompleted: root.refresh()

    function refresh() {
        root.chapters = DiaryStore.listChapters(query.text)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 10

        InkField {
            id: query

            Layout.alignment: Qt.AlignHCenter

            echoMode: TextInput.Normal
            placeholderText: "buscar capítulo"
            placeholderTextColor: Theme.inkFaint

            onTextChanged: debounce.restart()
        }

        Text {
            Layout.fillWidth: true

            visible: root.chapters.length === 0
            horizontalAlignment: Text.AlignHCenter
            text: query.text.trim() === "" ? "Nenhum capítulo ainda"
                                           : "Nenhum capítulo com esse nome"
            textFormat: Text.PlainText
            font.pixelSize: Theme.noticeSize
            color: Theme.inkMuted
        }

        ResultList {
            Layout.fillWidth: true
            Layout.fillHeight: true

            model: root.chapters

            onActivated: (item) => {
                DiaryStore.reveal(item.date, item.start, item.end)
                root.picked()
            }
        }
    }

    Timer {
        id: debounce

        interval: 150

        onTriggered: root.refresh()
    }

    // A chapter created or renamed on the page has to reach the list.
    Connections {
        target: DiaryStore

        function onChaptersChanged() { root.refresh() }
    }
}
```

- [ ] **Step 3: Write the test**

Acrescente a `tests/test_diary_page_qml.py`:

```python
def _find_chapter_pane(root):
    return _find(root, _has_property("chapters"))


def test_the_chapter_pane_lists_a_chapter_made_on_the_page(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    store.createChapter(5, 13)
    pane = _find_chapter_pane(root)
    assert pane is not None, "the chapter pane was never created"

    assert _until(lambda: len(pane.property("chapters")) == 1)
    assert pane.property("chapters")[0]["title"] == "A VIAGEM"


def test_a_search_result_reveals_the_passage(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("naquela manha de marco")
    _spin()

    found = store.findText("marco")
    assert len(found) == 1

    store.reveal(found[0]["date"], found[0]["start"], found[0]["end"])
    editor = _find_editor(root)
    assert _until(lambda: editor.property("selectedText") == "marco")
```

Run: `uv run pytest tests/test_diary_page_qml.py -q -k "chapter_pane or search_result"`
Expected: PASS

- [ ] **Step 4: Commit**

```bash
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run pytest -q
git add src/diario/qml/SearchPane.qml src/diario/qml/ChapterPane.qml tests/test_diary_page_qml.py
git commit -m "feat: add the word search and chapter list views"
```

---

### Task 14: README e a passada final

**Files:**
- Modify: `README.md`
- Modify: `docs/roadmap.md`

**Interfaces:**
- Consumes: tudo o que veio antes.
- Produces: nada de código.

- [ ] **Step 1: Update the README**

Em `README.md`, na seção **Uso**:

Troque `- O app sempre abre na página de hoje — a única editável.` por:

```markdown
- O app abre na página de hoje. **Todas as páginas são editáveis:** um capítulo
  começado ontem ainda recebe texto hoje, na página de ontem.
```

Acrescente, depois do item de **Destaques**:

```markdown
- **Capítulos:** selecione um trecho e escolha "Criar Capítulo" na barra que
  aparece embaixo dele. O trecho vira o título — maior, com uma régua sépia — e
  o texto seguinte pertence a ele até o próximo capítulo ou até você usar
  "Finalizar Capítulo" no botão direito. O nome do capítulo é o próprio texto:
  corrigir o título o renomeia em toda parte.
- **Busca (`Ctrl+P`):** um pergaminho sai da lateral esquerda com três vistas —
  um calendário (clique num dia escrito para ir até ele), uma busca por palavra
  (que ignora acento e caixa e leva direto ao trecho) e a lista de capítulos.
  `←` `→` trocam de vista, `Esc` ou `Ctrl+P` fecham.
```

Na seção **Navegação**, acrescente ao fim:

```markdown
  Depois de clicar dentro do texto, pressione `Esc` antes de usar as setas.
```

- [ ] **Step 2: Retire the roadmap item this work consumed**

Em `docs/roadmap.md`, apague a seção `## 2. Chegar numa página distante` inteira (linhas 63-132) e a `## Nota sobre a suíte` (linhas 134-140), cuja medição está refutada. O roadmap fica só com o item 1, "Auto-trancar por inatividade".

- [ ] **Step 3: Full verification**

```bash
uv run ruff format .
uv run ruff check .
uv run python tools/gen_qmltypes.py
uv run pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml
uv run pytest -q
```

Expected: tudo limpo, suíte verde, tempo total abaixo de 30 s.

- [ ] **Step 4: Manual smoke test**

Run: `uv run diario`

Confira, nesta ordem:
1. Escreva algo, selecione uma palavra, clique em **Criar Capítulo** — a palavra fica maior com uma régua embaixo.
2. Botão direito abaixo dela → **Finalizar Capítulo** está habilitado; acima do título, desabilitado.
3. `Ctrl+P` — o pergaminho sai da esquerda. `←` `→` trocam de vista. `Esc` fecha.
4. Vista **Capítulos** — o capítulo criado está lá; clicar nele volta à página com o título selecionado.
5. Vista **Palavras** — buscar sem acento acha a palavra com acento.
6. Volte uma página com `←` e escreva nela; feche e reabra o app; o texto está lá.
7. `Ctrl+` e `Ctrl-` — o título cresce junto com o corpo.

- [ ] **Step 5: Commit**

```bash
git add README.md docs/roadmap.md
git commit -m "docs: document chapters, the Ctrl+P panel and editable past pages"
```

---

## Notas para quem executa

**A ordem importa.** As Tasks 1-4 são puras e independentes do Qt; 5-7 são a borda; 8-13 são a tela. Nenhuma task depois da 1 compila sem ela.

**O `syncedText` do `DiaryPage.qml` não deve ser mexido.** Ele existe porque atribuir `editor.text` no código dispara `onTextChanged` de volta, às vezes muito depois — e sem ele o store toma o eco por digitação e sobrescreve a página. Com todas as páginas escrevíveis, essa proteção passa a valer para todas elas. `test_visiting_a_past_page_does_not_clobber_today` é o teste que o guarda.

**`FontPixelSize`, nunca `setFont`.** Está verificado neste ambiente: `setProperty(QTextFormat.Property.FontPixelSize, n)` deixa `fontFamilies()` em `None`, então a Tangerine Bold do editor é herdada. Um `QTextCharFormat.setFont(QFont())` levaria família e peso junto e trocaria a letra do diário pela do sistema.

**Rode `tools/gen_qmltypes.py` sempre que mexer numa `Property`, `Signal` ou `Slot` exposta ao QML.** O `qmllint` lê arquivos, não um interpretador rodando; sem isso ele confere o QML contra uma API velha e passa em tudo.
