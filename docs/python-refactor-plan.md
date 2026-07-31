# Python review & refactor plan

Scope: every `.py` in the project — `src/diario/` (7 files, 696 lines),
`tests/` (6 files, 806 lines), `tools/gen_qmltypes.py` (90 lines).

Overall the code is in good shape: docstrings explain *why*, the crypto module is
already a clean pure core, errors are mostly caught narrowly, and the tests cover
real regressions (pixel-level checks for the wave, an end-to-end reopen). The work
below is mostly about **decomposition, typing, and two latent bugs** — not a rewrite.

Ordered by risk, not by file.

---

## Phase 0 — Tooling (do this first; it makes the rest mechanical)

**0.1 Add ruff to `pyproject.toml`.** There is no lint or format config today, which
is why the import blocks are in three different styles and three lines exceed 88
chars (`diary_store.py:58`, `diary_store.py:208`, `conftest.py:18`).

```toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = ["E", "W", "F", "I", "N", "UP", "B", "SIM", "C4", "RET", "PTH", "ARG"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["ARG"]          # pytest fixtures are unused-by-name on purpose
```

Add `ruff>=0.6` to `[dependency-groups] dev`. Then `ruff format .` and
`ruff check --fix .`.

**0.2 Fix what the formatter cannot.**
- Remove the unused `from PySide6.QtGui import QColor` in `tests/test_diary_page_qml.py:12`.
- Reflow the grid-style imports (`diary_store.py:12-13`, `test_diary_page_qml.py:10-11`,
  `test_preferences.py:5-6`) to one-name-per-line with a trailing comma.
- Make intra-package imports uniformly **absolute** (`diary_store.py:16-17` mixes
  `from diario import crypto` with `from .qmlmodule import ...`). Absolute is the
  form main.py already needs under PyInstaller — document the reason once, in
  `qmlmodule.py`, and drop the per-file repetition. Note the existing constraint
  from `gen_qmltypes.py`: `pyside6-metaobjectdump` chokes on *bare* relative
  imports (`from . import x`), so this change is also the safer one.

---

## Phase 1 — Correctness (two real bugs, one type hole)

**1.1 `DiaryStore.unlock` crashes on a decryptable-but-malformed payload.**
`diary_store.py:147-148` does `json.loads(...)` and `data["pages"]` with no guard.
A truncated-then-resealed file, or a future format change, raises `JSONDecodeError`
or `KeyError` *inside a `@Slot(str, result=bool)`* — PySide swallows it into a
traceback and hands QML a garbage return. Every other failure mode in this method
is handled and reported to the user; this one is not.

Extend the existing `except` chain with a third arm mapping malformed JSON onto the
same `_corrupted = True` + `CORRUPTED_MESSAGE` path already used for
`InvalidFileFormat` — the user-facing meaning is identical ("restore the .bak").

**1.2 `saveNow` after `finalize` raises `RuntimeError`.**
`finalize` (`diary_store.py:216-222`) calls `self._executor.shutdown(wait=True)`,
after which `saveNow`'s `self._executor.submit(...)` (line 213) raises
*"cannot schedule new futures after shutdown"*. `finalize` stops the autosave timer,
but `saveNow` is a public `@Slot` reachable from QML and the timer can be re-armed by
any `setTodayText` / `toggleHighlight` that lands after `aboutToQuit`. Add a
`self._closed` flag set by `finalize` and checked in `saveNow` alongside the existing
state/corrupted guards.

**1.3 `_write_encrypted(key: bytes, salt: bytes, ...)` is called with `bytes | None`.**
`self._key` and `self._salt` are `bytes | None` (lines 61-62). They happen to be
non-`None` whenever the `STATE_UNLOCKED` guard passes, but nothing expresses that.
Introduce a small `_Sealed(NamedTuple)` holding `key` and `salt` as one `bytes`
pair, stored as `self._sealed: _Sealed | None`. One `if self._sealed is None: return`
guard then makes the whole write path type-sound and drops a parameter from
`_write_encrypted`.

---

## Phase 2 — `diary_store.py` decomposition (253 lines, the densest file)

**2.1 Give a page a type.** `self._pages: list[dict]` with the shape documented in a
trailing comment (line 59) is the root of most of the remaining vagueness — it makes
`currentHighlights -> list`, `wave_segments(document, ranges)` and every test index
untyped. Because pages are serialised straight to JSON, a `TypedDict` is the right
record here, not a dataclass (zero conversion cost, `json.dumps` keeps working):

```python
class Page(TypedDict):
    date: str
    text: str
    highlights: list[list[int]]
```

Then `_pages: list[Page]`, `currentHighlights -> list[list[int]]`, and a module-level
`def _blank_page(date: str) -> Page` replaces the three inline literals at lines
121, 153-154 and in the tests.

**2.2 Extract the duplicated "a new page set is live" broadcast.**
`createPassword` (125-127) and `unlock` (157-159) end with the identical three-emit
block. One `def _announce_reload(self) -> None` covers both.

**2.3 Split `unlock` (28 statements, ≥5 jobs).** It reads a file, decrypts, parses,
normalises, appends today, mutates four attributes and emits. Cut a **pure** helper
out of the middle — this is the function the tests most want to reach without a
temp file and a password:

```python
def load_pages(payload: bytes, today: str) -> list[Page]:
    """Return every stored page, sorted, with today's page guaranteed last."""
```

`unlock` keeps only the I/O and the state mutation, dropping to ~12 statements.

**2.4 Extract a pure `toggle_range`.** `toggleHighlight` (175-188) currently builds an
`overlapping` list and then filters against it with `h not in overlapping` — O(n²) and
two passes to express one partition. One pass, and pure:

```python
def toggle_range(ranges: list[list[int]], start: int, end: int) -> list[list[int]]:
    """Return `ranges` with anything overlapping [start, end) removed, or it added."""

    kept = [r for r in ranges if r[1] <= start or r[0] >= end]

    return kept if len(kept) < len(ranges) else sorted([*ranges, [start, end]])
```

The slot becomes a guard, a call, and two emits.

**2.5 Split `_write_encrypted` (18 statements, nested try/finally, 3 jobs).**
Encryption, atomic replace, and backup rotation are separable:

- `def _atomic_write(path: Path, blob: bytes) -> None` — mkstemp, fsync, `os.replace`,
  cleanup. Nothing diary-specific; testable on its own.
- `def _rotate_backup(path: Path) -> None` — the `copy2` to `.bak`.
- `_write_encrypted` becomes: encrypt, rotate, write, wrapped in the error report.

**2.6 Narrow `except Exception` (line 247).** The intent — "never let the writer
thread die silently" — is correct, but it currently also swallows `TypeError` from a
bad refactor and `RuntimeError` from a deleted QObject. Catch `(OSError, ValueError,
InvalidTag)` explicitly for the reportable cases, keep a final `except Exception` that
re-raises after emitting so the traceback still surfaces in development.

**2.7 Deduplicate the payload.** `saveNow` (211-212) and `_save_sync` (225-226) build
the same JSON blob. One `def _payload(self) -> bytes`.

**2.8 Inject `today`.** `self._today = _today_iso()` (line 63) forces four tests to
`monkeypatch.setattr(mod, "_today_iso", ...)` — reaching through a module into a
private. Accept it as a keyword instead:

```python
def __init__(self, data_file=None, *, today: str | None = None, parent=None):
    self._today = today or _today_iso()
```

No behaviour change; the tests lose their monkeypatching entirely.

**2.9 Small ones.** Move the `_qml_instance` class attribute (line 72) above
`__init__` — a class attribute declared *between* methods reads as a mistake. Rename
`d` to `date` in `currentDate`. Type the `parent` parameters as `QObject | None`.
Rename the unused `create(engine)` parameter to `_engine`. Consider a
`StateName = Literal["first_run", "locked", "unlocked"]` alias so `_set_state` is
checkable (a `StrEnum` would also work but adds marshalling risk on the QML boundary
for no gain).

---

## Phase 3 — `highlight_marker.py` (188 lines)

**3.1 `wave_segments` is the worst function in the codebase** (three nesting levels,
a `while` loop over a sequence, a `range(len())` loop, ~20 statements). Split it into
two generators plus a thin driver:

```python
def _blocks_in(document: QTextDocument, start: int, end: int) -> Iterator[QTextBlock]:
    """Yield each block the character span [start, end) touches."""


def _line_spans(block: QTextBlock, start: int, end: int) -> Iterator[WaveSegment]:
    """Yield one segment per visual line of `block` inside [start, end)."""
```

The `while block.isValid()` loop (line 54) is exactly the case the guidance rules out
— iteration over a known sequence — and becomes a generator with a `yield`. The
`for i in range(layout.lineCount())` (line 60) becomes
`for i in range(...)` → `line = layout.lineAt(i)` inside `_line_spans`, still a loop
but a 6-statement one instead of a triple nest. `wave_segments` then reads as one
comprehension over `_blocks_in` and stays as the public, tested entry point.

**3.2 Name the tuple.** `list[tuple]` (line 39) with the field meanings in a docstring
becomes a `NamedTuple`:

```python
class WaveSegment(NamedTuple):
    x1: float
    x2: float
    baseline: float
    line_height: float
```

Existing tests index positionally (`segments[0][2]`) and keep passing unchanged, but
`draw_waves` and future readers get `segment.baseline`.

**3.3 Group `_wave_path`'s geometry.** Five parameters (line 76), three of them
derived from the same line height at the call site through a 4-line nested expression
(101-104). Introduce `class WaveStyle(NamedTuple): amplitude, wavelength, pen_width`
plus `def _style_for(line_height: float) -> WaveStyle`. `draw_waves`'s loop body then
binds two named intermediates instead of nesting `max(...)` calls inside `drawPath`.

**3.4 Replace the accumulator `while` in `_wave_path` (81-84)** with a sampled-points
comprehension over a computed step count — `path.lineTo` still needs the loop, but the
`x` bookkeeping disappears:

```python
steps = max(1, ceil((x2 - x1) / max(0.75, wavelength / 8.0)))
for i in range(1, steps + 1):
    x = x1 + (x2 - x1) * i / steps
    path.lineTo(x, y + amplitude * sin(TAU * (x - x1) / wavelength))
```

**3.5 Type the `ranges` parameters.** `wave_segments(document, ranges)` and
`draw_waves(painter, document, ranges)` take an untyped `ranges`; both want
`Sequence[tuple[int, int]] | Sequence[list[int]]` — define one
`Ranges = Sequence[Sequence[int]]` alias, since QML hands over lists and Python hands
over tuples.

**3.6 Signature honesty.** The `document` setter (line 125) is annotated
`QQuickTextDocument` but explicitly handles `None` two lines down — widen to
`QQuickTextDocument | None`. Add a brief comment on `_detach`'s
`except (RuntimeError, TypeError): pass` (186-188) saying *which* disconnects legally
fail (already-destroyed document, never-connected signal), so it doesn't read as a
blanket swallow.

---

## Phase 4 — `main.py`, `preferences.py`, `qmlmodule.py`

**4.1 Split `main()` (18 statements, 4 jobs).** Extract:

- `def _single_instance_lock() -> QLockFile | None` — returns the held lock, or
  `None` when another copy is running. **Keep the returned lock bound in `main()`**;
  the current code relies on the local outliving `app.exec()`, which a careless
  extraction would break.
- `def _load_fonts() -> None` — the two `addApplicationFont` calls.
- `main()` keeps: app construction, lock check + message box, font load, singleton
  wiring, engine load, `exec`.

**4.2 Stop poking `_qml_instance` from outside the class.** `main.py:48-49` and
`test_diary_page_qml.py:41-42` and `:66-67` all assign a private class attribute
belonging to another module. `qmlmodule.py` already owns the read side (`provided`);
give it the write side too:

```python
def provide(cls: type[T], instance: T | None) -> None:
    """Choose the instance the engine will adopt for `cls`'s singleton."""
```

Callers become `provide(DiaryStore, store)` / `provide(DiaryStore, None)`.

**4.3 Type `provided`.** It is currently `def provided(cls, *args, **kwargs):` with no
annotations at all — the one function every singleton flows through. Make it generic:
`def provided(cls: type[T], *args: object, **kwargs: object) -> T`. Also replace
`getattr(cls, "_qml_instance", None) or cls(...)` with an explicit `is None` test;
`or` on a QObject works only because QObject defines no `__bool__`.

**4.4 `preferences.py` — make the parse pure.** `_load` (74-80) mixes reading, parsing,
clamping and a four-type `except ... : pass`. Split:

```python
def parse_font_size(text: str) -> int | None:
    """Return the clamped stored size, or None if the file is unusable."""
```

`_load` becomes read-or-default plus one call, and `parse_font_size` gets tested
directly against the six damaged-content cases currently going through the filesystem
in `test_damaged_file_falls_back_to_the_default`.

**4.5 `preferences.py` small ones.** Same `_qml_instance`-declared-mid-class placement
issue as `DiaryStore` (line 42); same untyped `parent`; same unused `create(engine)`.

**4.6 Optional: `QApplication` → `QGuiApplication` in `main.py`.** The whole QtWidgets
stack is imported (line 10) for a single `QMessageBox` on the already-running path.
Replacing it with a QML dialog or a plain stderr message would meaningfully shrink the
PyInstaller bundle. Behaviour change — flagging, not recommending blindly.

---

## Phase 5 — Tests

**5.1 Collapse the four `findChildren` scanners.** `_find_editor`, `_find_page`,
`_find_shortcut`, `_find_edge_zones` (`test_diary_page_qml.py:70-99`) are the same
loop four times. One `def _find(root, predicate)` plus four one-line predicates.

**5.2 Fix the two pixel-counting comprehensions — both correctness-of-style and speed.**
`_changed_pixels` (318-323) and `_painted_pixels` (`test_highlight_marker.py:77-78`)
are double-`for`-plus-`if` comprehensions, the shape the guidance says to unwind. They
are also genuinely slow: `_changed_pixels` makes 600 000 Python-level `pixelColor`
calls *per comparison*, and the highlight tests do three comparisons each. Compare
raw buffers instead:

```python
def _changed_pixels(before: QImage, after: QImage) -> int:
    """Count pixels that differ between two grabs of the same window."""

    a = before.convertToFormat(QImage.Format.Format_RGB32)
    b = after.convertToFormat(QImage.Format.Format_RGB32)
    if a.size() != b.size():
        raise ValueError("grabs must be the same size")

    words = zip(
        memoryview(a.constBits()).cast("I"),
        memoryview(b.constBits()).cast("I"),
        strict=True,
    )

    return sum(1 for x, y in words if x != y)
```

Verify the existing thresholds (`> 150`, `< drawn * 0.2`) still hold — RGB32 has no
scanline padding at these widths, so the counts should match the current ones exactly,
but confirm rather than assume. Put the shared helper in a new `tests/pixels.py`.

**5.3 Drop the `_today_iso` monkeypatching** once Phase 2.8 lands: `_two_day_diary`
(`test_diary_store.py:92-104`) and the three `test_diary_page_qml.py` tests that do
`from diario import diary_store as mod` inside the function body all become
`DiaryStore(data_file=path, today="2026-07-18")`. This removes the only
imports-inside-functions in the suite.

**5.4 Reduce private-attribute reliance.** `test_diary_store.py` touches `_pages`,
`_save_sync`, `_executor` and `_autosave`. `_autosave` and `_executor` are legitimate
(the tests are *about* debounce and thread shutdown). But `first._pages[0]["text"] =
... ; first._save_sync()` (lines 41-42, 79-80) is just `setTodayText` + `finalize`
written the long way — switch those two.

**5.5 Fix the `conftest.py` import-order violation properly.** `os.environ.setdefault
("QT_QPA_PLATFORM", "offscreen")` sits above the imports (line 3) because it must run
before Qt loads. Rather than a `# noqa: E402`, move the `QGuiApplication` import
*inside* the `qapp` fixture — nothing else in the file needs Qt at module scope, and
the imports then sit where they belong.

**5.6 `test_smoke.py`** asserts `diario.__doc__` is non-empty, which tests the
docstring rather than the package. Make it assert the QML-facing surface imports
cleanly (`from diario.diary_store import DiaryStore`) — that is the failure this file
is presumably guarding against under PyInstaller.

---

## Phase 6 — `tools/gen_qmltypes.py`

**6.1 Stop duplicating the module identity.** `MODULE = "Diario"` and `MAJOR = "1"`
(lines 32-33) restate `QML_IMPORT_NAME` / `QML_IMPORT_MAJOR_VERSION`, whose entire
stated purpose in `qmlmodule.py` is to be the single place that decides these. The
package is installed, so import them.

**6.2 Split `main()` (25 statements, 4 jobs).** `_dump_metaobjects() -> str`,
`_generate_qmltypes(dump: str, out: Path) -> int`, `_write_qmldir(out: Path) -> None`,
and a `main()` that sequences them. Note while splitting that `registrar.returncode`
is currently read *after* the `with tempfile.TemporaryDirectory()` block has exited
(lines 61-76) — correct, but it reads as a bug and the split fixes the impression.

**6.3 Add `check=False` explicitly** to both `subprocess.run` calls; return codes are
handled by hand and the explicit kwarg says so.

---

## Suggested sequencing

| Step | Phases | Why here |
|---|---|---|
| 1 | 0 | Mechanical; makes every later diff readable |
| 2 | 1 | Two user-visible bugs; small, independent |
| 3 | 2.1 → 2.9 | Biggest file; 2.1 (`Page`) unblocks the rest |
| 4 | 5.3, 5.4 | Depends on 2.8 |
| 5 | 3 | Self-contained; well covered by existing tests |
| 6 | 4, 6 | Small files, low risk |
| 7 | 5.1, 5.2, 5.5, 5.6 | Test hygiene last, once the API is settled |

Run `pytest` after each phase — the suite already covers the behaviour every one of
these changes must preserve, and Phase 5.2 is the only step that touches how a test
decides pass/fail.
