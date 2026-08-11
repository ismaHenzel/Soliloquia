"""DiaryStore: the single backend object exposed to QML.

The pure core -- `Page`, `load_pages`, `toggle_range` and `blank_page` --
moved to `page.py` so chapters, search and edit tests can import it without
PySide6. This module is what is left: `DiaryStore` wiring that pure core to
signals, a debounce timer and a file.
"""

from __future__ import annotations

import hmac
import json
import os
import shutil
import tempfile
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path
from typing import Final, Literal, NamedTuple

from PySide6.QtCore import Property, QObject, QStandardPaths, QTimer, Signal, Slot
from PySide6.QtQml import QmlElement, QmlSingleton

from diario.core import crypto
from diario.core.chapters import (
    chapters_of,
    close_chapter,
    open_chapter,
    remove_chapter,
    unclosed_at,
)
from diario.core.edits import edit_span, shift_chapters, shift_ranges
from diario.core.page import (
    DiaryFormatError,
    Page,
    blank_page,
    load_pages,
    today_iso,
    toggle_range,
)
from diario.core.search import (
    DEFAULT_LIMIT,
    filter_chapters,
    find_occurrences,
    written_dates,
)
from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,  # noqa: F401  re-exported for qmltyperegistrar
    QML_IMPORT_NAME,  # noqa: F401  re-exported for qmltyperegistrar
    provided,
)

StateName = Literal["first_run", "locked", "unlocked"]

STATE_FIRST_RUN: Final[StateName] = "first_run"
STATE_LOCKED: Final[StateName] = "locked"
STATE_UNLOCKED: Final[StateName] = "unlocked"

AUTOSAVE_DEBOUNCE_MS: Final = 2000


class _Sealed(NamedTuple):
    """The key material a save needs, kept together so neither half goes missing."""

    key: bytes
    salt: bytes


# ------------------------------------------------------------------- files


def default_data_file() -> Path:
    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation
    )
    return Path(base) / "diary.enc"


def backup_of(path: Path) -> Path:
    """Where `_rotate_backup` keeps the previous good file."""

    return path.with_suffix(path.suffix + ".bak")


def _rotate_backup(path: Path) -> None:
    """Keep the previous good file as `<name>.bak` before it is overwritten."""

    if path.exists():
        shutil.copy2(path, backup_of(path))


def _atomic_write(path: Path, blob: bytes) -> None:
    """Replace `path` with `blob`, leaving the old contents intact on failure."""

    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".diary-", suffix=".tmp")
    tmp = Path(name)

    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(blob)
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


# ------------------------------------------------------------ the QML edge


@QmlElement
@QmlSingleton
class DiaryStore(QObject):
    _qml_instance: DiaryStore | None = None

    stateChanged = Signal()
    pageCountChanged = Signal()
    currentPageChanged = Signal()
    highlightsChanged = Signal()
    chaptersChanged = Signal()
    revealRequested = Signal(int, int)
    # (key, detail): the key names what went wrong, for Strings to translate;
    # the detail is the operating system's own message, which no table of
    # ours could translate anyway. Both are empty-string when unused.
    errorOccurred = Signal(str, str)
    saveFailed = Signal(str, str)

    def __init__(
        self,
        data_file: Path | None = None,
        *,
        today: str | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._data_file = (
            Path(data_file) if data_file is not None else default_data_file()
        )
        self._today = today or today_iso()

        self._pages: list[Page] = []
        self._index = 0
        self._sealed: _Sealed | None = None
        self._corrupted = False
        self._closed = False
        self._state: StateName = (
            STATE_LOCKED if self._data_file.exists() else STATE_FIRST_RUN
        )

        self._executor = ThreadPoolExecutor(max_workers=1)
        self._autosave = QTimer(self)
        self._autosave.setSingleShot(True)
        self._autosave.setInterval(AUTOSAVE_DEBOUNCE_MS)
        self._autosave.timeout.connect(self.saveNow)

    @staticmethod
    def create(_engine) -> DiaryStore:
        """Hands QML the store `main()` or a test configured. See `provided`."""
        return provided(DiaryStore)

    # ------------------------------------------------------- properties
    @Property(str, notify=stateChanged)
    def state(self) -> str:
        return self._state

    @Property(int, notify=pageCountChanged)
    def pageCount(self) -> int:
        return len(self._pages)

    @Property(int, notify=currentPageChanged)
    def currentIndex(self) -> int:
        return self._index

    @Property(str, notify=currentPageChanged)
    def currentDate(self) -> str:
        """The page's date as it is stored, in ISO.

        Written out by `Strings.dateOf`, not here: a store that formatted
        dates would need to be told the language, and then a test of "a wrong
        password is refused" would need one too.
        """
        if not self._pages:
            return ""
        return self._pages[self._index]["date"]

    @Property(str, notify=currentPageChanged)
    def currentText(self) -> str:
        return self._pages[self._index]["text"] if self._pages else ""

    @Property(bool, notify=currentPageChanged)
    def currentIsToday(self) -> bool:
        return bool(self._pages) and self._pages[self._index]["date"] == self._today

    @Property("QVariantList", notify=highlightsChanged)
    def currentHighlights(self) -> list[list[int]]:
        if not self._pages:
            return []
        return [list(h) for h in self._pages[self._index]["highlights"]]

    @Property("QVariantList", notify=chaptersChanged)
    def currentChapterTitles(self) -> list[list[int]]:
        """The title spans on this page, for the formatter and the sepia rule."""
        if not self._pages:
            return []
        return [[c["start"], c["end"]] for c in self._pages[self._index]["chapters"]]

    @Property("QVariantList", notify=pageCountChanged)
    def writtenDates(self) -> list[str]:
        return written_dates(self._pages)

    @Property(int, constant=True)
    def searchLimit(self) -> int:
        return DEFAULT_LIMIT

    # ------------------------------------------------ password lifecycle
    @Slot(str, result=bool)
    def createPassword(self, password: str) -> bool:
        if not password:
            self.errorOccurred.emit("emptyPassword", "")
            return False

        salt = crypto.generate_salt()
        self._sealed = _Sealed(crypto.derive_key(password, salt), salt)
        self._pages = [blank_page(self._today)]
        self._index = 0

        self._save_sync()
        self._set_state(STATE_UNLOCKED)
        self._announce_reload()

        return True

    @Slot(str, result=bool)
    def unlock(self, password: str) -> bool:
        try:
            blob = self._data_file.read_bytes()
            salt = crypto.extract_salt(blob)
            key = crypto.derive_key(password, salt)
            pages = load_pages(crypto.decrypt(key, blob), self._today)
        except (crypto.InvalidFileFormatError, DiaryFormatError):
            self._corrupted = True
            self.errorOccurred.emit("corrupted", "")
            return False
        except crypto.DecryptionError:
            self.errorOccurred.emit("wrongPassword", "")
            return False
        except OSError as exc:
            self.errorOccurred.emit("readFailed", str(exc))
            return False

        self._sealed = _Sealed(key, salt)
        self._pages = pages
        self._index = len(pages) - 1

        self._set_state(STATE_UNLOCKED)
        self._announce_reload()

        return True

    @Slot()
    def lock(self) -> None:
        """Save, then put the diary away: no key and no pages left in memory.

        Order matters. `_can_save` only allows a write while unlocked, so the
        save has to happen before the state changes -- and the wipe after it,
        since keeping the plaintext in RAM would make locking cosmetic. A write
        already in flight is unharmed: it carries its own copy of both.
        """
        if self._state != STATE_UNLOCKED:
            return

        self._autosave.stop()
        if self._can_save():
            self._save_sync()

        self._sealed = None
        self._pages = []
        self._index = 0

        self._set_state(STATE_LOCKED)
        self._announce_reload()

    @Slot(str, result=bool)
    def verifyPassword(self, password: str) -> bool:
        """Whether `password` is the one this diary is sealed with.

        Derives with the salt already in memory: no read, no decryption. And
        `compare_digest` rather than `==`, because comparing secrets by
        equality answers in how long it takes how much of the guess was right.
        """
        if self._state != STATE_UNLOCKED or self._sealed is None:
            return False

        return hmac.compare_digest(
            crypto.derive_key(password, self._sealed.salt), self._sealed.key
        )

    @Slot(str, result=bool)
    def changePassword(self, password: str) -> bool:
        """Seal the diary again under a new password.

        Nothing is decrypted: the pages are already here. A new salt, a new
        key, one write.

        The worker is drained first. `saveNow` binds the key as an argument at
        submit time, so a write still in flight carries the *old* one; landing
        after the re-seal it would put a diary under the abandoned password
        back at `diary.enc`, and the new password would stop opening anything.

        The old `.bak` goes last, and only once the write is known to have
        landed. It is a whole diary under the password being abandoned, and
        leaving it would make the change a gesture -- the corruption message
        this app shows names that very file as the way back. The cost is a
        short while with no copy, until the next save writes one under the new
        key.

        A write that fails takes the new key down with it. The file on disk is
        still sealed with the old password, so keeping the new one in memory
        would leave the store answering `verifyPassword` for a lock the file
        does not have, and the next autosave would seal it under a password
        the reader was told had failed.

        A `.bak` that refuses to go is reported and answered `False`, even
        though the new password is by then real and on disk. Unwrapped, that
        `unlink` threw out of a slot and QML read the exception as a falsy
        answer with nothing said; `False` keeps the screen where it was and
        now carries a sentence saying why. The one answer that would be wrong
        here is "done": a whole diary under the abandoned password is still
        sitting next to the new one.
        """
        if not password:
            self.errorOccurred.emit("emptyPassword", "")
            return False
        if self._state != STATE_UNLOCKED or self._sealed is None:
            return False

        self._autosave.stop()
        self._restart_worker()

        abandoned = self._sealed
        salt = crypto.generate_salt()
        self._sealed = _Sealed(crypto.derive_key(password, salt), salt)

        if not self._save_sync():
            self._sealed = abandoned
            return False

        try:
            backup_of(self._data_file).unlink(missing_ok=True)
        except OSError as exc:
            self.errorOccurred.emit("oldCopyNotRemoved", str(exc))
            return False

        return True

    @Slot(result=bool)
    def destroy(self) -> bool:
        """Erase the diary from the disk and from memory, and start over.

        Only an open diary can be destroyed. The password gate lives in QML,
        where a wrong `onTriggered` is one line; an irreversible operation
        should cost more than one mis-wired signal.

        The order is the whole of it:

        1. stop the timer, so nothing new is scheduled;
        2. change the state, so `_can_save` refuses anything new;
        3. drain the worker and put a fresh one in its place. The drain is why
           the deletes come after: a write already in flight would otherwise
           land on the other side of them and put the diary back. The
           replacement rides along here, above everything that can fail out of
           this function, so that a destruction that dies on a bad `unlink`
           still leaves the session somewhere to save;
        4. only then delete, both files;
        5. wipe what is in memory.

        A delete that fails puts step 2 back before it answers. The state moves
        early on purpose -- it is what stops `_can_save` while the worker is
        drained, and the drain tests turn on that ordering -- so the failing
        branch unwinds it rather than moving it, and the session is left
        exactly as it was found: unlocked, holding its pages and its key. Left
        at `first_run` it sat on a decrypted diary that `verifyPassword`
        refused to answer for, so the screen could neither try again nor say
        anything true, while `diary.enc` was still on the disk and still opened
        with the old password.

        The screen does not swap here: `Main.qml` is showing a threshold, and a
        threshold outranks the state. It swaps when the caller closes it.
        """
        if self._closed or self._state != STATE_UNLOCKED:
            return False

        self._autosave.stop()
        self._set_state(STATE_FIRST_RUN)
        self._restart_worker()

        try:
            self._data_file.unlink(missing_ok=True)
            backup_of(self._data_file).unlink(missing_ok=True)
        except OSError as exc:
            self._set_state(STATE_UNLOCKED)
            self.errorOccurred.emit("destroyFailed", str(exc))
            return False

        self._pages = []
        self._index = 0
        self._sealed = None
        self._corrupted = False

        self._announce_reload()

        return True

    # ------------------------------------------- writing and highlights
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

    @Slot(int, int)
    def toggleHighlight(self, start: int, end: int) -> None:
        if start >= end or not self._pages:
            return

        page = self._pages[self._index]
        page["highlights"] = toggle_range(page["highlights"], start, end)

        self.highlightsChanged.emit()
        self._autosave.start()

    @Slot(int, int)
    def createChapter(self, start: int, end: int) -> None:
        if start >= end or not self._pages:
            return

        page = self._pages[self._index]
        page["chapters"] = open_chapter(page, start, end)

        self.chaptersChanged.emit()
        self._autosave.start()

    @Slot(int, int)
    def removeChapter(self, start: int, end: int) -> None:
        """Undo the chapter whose title someone selected again.

        The words stay: this is the way back from a chapter made by mistake,
        not a way to delete a passage.
        """
        if start >= end or not self._pages:
            return

        page = self._pages[self._index]
        remaining = remove_chapter(page, start, end)
        if len(remaining) == len(page["chapters"]):
            return  # the selection titled nothing

        page["chapters"] = remaining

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

    # --------------------------------------------------------- navigation
    @Slot()
    def goPrevious(self) -> None:
        if self._index > 0:
            self._index -= 1
            self.currentPageChanged.emit()
            self.highlightsChanged.emit()
            self.chaptersChanged.emit()

    @Slot()
    def goNext(self) -> None:
        if self._index < len(self._pages) - 1:
            self._index += 1
            self.currentPageChanged.emit()
            self.highlightsChanged.emit()
            self.chaptersChanged.emit()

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
            occurrence._asdict() for occurrence in find_occurrences(self._pages, query)
        ]

    @Slot(str, result="QVariantList")
    def listChapters(self, query: str) -> list[dict[str, object]]:
        matched = filter_chapters(chapters_of(self._pages), query)

        return [
            {
                "date": ref.date,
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

    # -------------------------------------------------------- persistence
    @Slot()
    def saveNow(self) -> None:
        """Serialize here (a cheap snapshot); encrypt and write on the worker."""
        if not self._can_save():
            return

        write = self._executor.submit(
            self._write_encrypted, self._sealed, self._payload()
        )
        write.add_done_callback(self._report_unexpected_failure)

    @Slot()
    def finalize(self) -> None:
        """Final synchronous save; connected to QGuiApplication.aboutToQuit."""
        self._autosave.stop()
        self._executor.shutdown(wait=True)

        if self._can_save():
            self._save_sync()

        # The executor is gone from here on. A late autosave timeout or a QML
        # call would otherwise reach `submit` and raise out of a slot.
        self._closed = True

    # ------------------------------------------------------------- internals
    def _can_save(self) -> bool:
        """Whether a save may run at all: unlocked, intact and still open."""
        return (
            self._state == STATE_UNLOCKED
            and not self._corrupted
            and not self._closed
            and self._sealed is not None
        )

    def _payload(self) -> bytes:
        """Snapshot every page as UTF-8 JSON, ready to be sealed."""
        return json.dumps({"pages": self._pages}, ensure_ascii=False).encode("utf-8")

    def _restart_worker(self) -> None:
        """Wait for a write in flight to land, then hand over a fresh worker.

        `shutdown` waits for the queue to empty and then closes the executor
        for good, so the replacement is part of the same move: whatever comes
        next -- an autosave, a password created a moment from now -- still
        needs somewhere to run. Nothing is replaced after `finalize`, which is
        the session's promise that there is no next.
        """
        self._executor.shutdown(wait=True)

        if not self._closed:
            self._executor = ThreadPoolExecutor(max_workers=1)

    def _save_sync(self) -> bool:
        """Encrypt and write on the calling thread, for setup and shutdown.

        Returns whether the diary reached the disk, for the one caller that
        cannot go on without knowing -- `changePassword`, which deletes the
        last readable copy on the strength of this answer.
        """
        if self._sealed is None:
            return False
        return self._write_encrypted(self._sealed, self._payload())

    def _write_encrypted(self, sealed: _Sealed, payload: bytes) -> bool:
        """Seal `payload` and put it on disk, keeping the previous file as .bak."""
        try:
            blob = crypto.encrypt(sealed.key, sealed.salt, payload)
            _rotate_backup(self._data_file)
            _atomic_write(self._data_file, blob)
        except OSError as exc:
            # A full, read-only or vanished disk: the one failure the reader can
            # actually act on, and the only one worth interrupting them for.
            self.saveFailed.emit("saveFailed", str(exc))
            return False

        return True

    def _report_unexpected_failure(self, write: Future) -> None:
        """Surface a worker-thread crash the Future would otherwise swallow."""
        exc = write.exception()
        if exc is not None:
            self.saveFailed.emit("saveFailed", str(exc))

    def _announce_reload(self) -> None:
        """Tell QML that a whole new set of pages is live."""
        self.pageCountChanged.emit()
        self.currentPageChanged.emit()
        self.highlightsChanged.emit()
        self.chaptersChanged.emit()

    def _set_state(self, state: StateName) -> None:
        if self._state != state:
            self._state = state
            self.stateChanged.emit()
