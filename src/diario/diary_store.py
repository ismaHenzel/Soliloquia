"""DiaryStore: the single backend object exposed to QML."""
from __future__ import annotations

import datetime
import json
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PySide6.QtCore import (Property, QObject, QStandardPaths, QTimer, Signal,
                            Slot)

from . import crypto

STATE_FIRST_RUN = "first_run"
STATE_LOCKED = "locked"
STATE_UNLOCKED = "unlocked"

AUTOSAVE_DEBOUNCE_MS = 2000

_MONTHS_PT = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]

CORRUPTED_MESSAGE = (
    "O arquivo do diário está corrompido e não será sobrescrito. "
    "Restaure a cópia diary.enc.bak (na mesma pasta) e abra novamente."
)


def _today_iso() -> str:
    return datetime.date.today().isoformat()


def default_data_file() -> Path:
    base = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation)
    return Path(base) / "diary.enc"


class DiaryStore(QObject):
    stateChanged = Signal()
    pageCountChanged = Signal()
    currentPageChanged = Signal()
    highlightsChanged = Signal()
    errorOccurred = Signal(str)
    saveFailed = Signal(str)

    def __init__(self, data_file: Path | None = None, parent=None):
        super().__init__(parent)
        self._data_file = Path(data_file) if data_file is not None else default_data_file()
        self._pages: list[dict] = []  # [{"date", "text", "highlights"}], sorted by date
        self._index = 0
        self._key: bytes | None = None
        self._salt: bytes | None = None
        self._today = _today_iso()
        self._corrupted = False
        self._state = STATE_LOCKED if self._data_file.exists() else STATE_FIRST_RUN
        self._executor = ThreadPoolExecutor(max_workers=1)
        self._autosave = QTimer(self)
        self._autosave.setSingleShot(True)
        self._autosave.setInterval(AUTOSAVE_DEBOUNCE_MS)
        self._autosave.timeout.connect(self.saveNow)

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
        if not self._pages:
            return ""
        d = datetime.date.fromisoformat(self._pages[self._index]["date"])
        return f"{d.day} de {_MONTHS_PT[d.month - 1]} de {d.year}"

    @Property(str, notify=currentPageChanged)
    def currentText(self) -> str:
        return self._pages[self._index]["text"] if self._pages else ""

    @Property(bool, notify=currentPageChanged)
    def currentIsToday(self) -> bool:
        return bool(self._pages) and self._pages[self._index]["date"] == self._today

    @Property("QVariantList", notify=highlightsChanged)
    def currentHighlights(self) -> list:
        if not self._pages:
            return []
        return [list(h) for h in self._pages[self._index]["highlights"]]

    # ------------------------------------------------ password lifecycle
    @Slot(str, result=bool)
    def createPassword(self, password: str) -> bool:
        if not password:
            self.errorOccurred.emit("A senha não pode ser vazia")
            return False
        self._salt = crypto.generate_salt()
        self._key = crypto.derive_key(password, self._salt)
        self._pages = [{"date": self._today, "text": "", "highlights": []}]
        self._index = 0
        self._save_sync()
        self._set_state(STATE_UNLOCKED)
        self.pageCountChanged.emit()
        self.currentPageChanged.emit()
        self.highlightsChanged.emit()
        return True

    @Slot(str, result=bool)
    def unlock(self, password: str) -> bool:
        try:
            blob = self._data_file.read_bytes()
            salt = crypto.extract_salt(blob)
            key = crypto.derive_key(password, salt)
            plaintext = crypto.decrypt(key, blob)
        except crypto.InvalidFileFormat:
            self._corrupted = True
            self.errorOccurred.emit(CORRUPTED_MESSAGE)
            return False
        except crypto.DecryptionError:
            self.errorOccurred.emit("Senha incorreta")
            return False
        except OSError as exc:
            self.errorOccurred.emit(f"Não foi possível ler o diário: {exc}")
            return False
        data = json.loads(plaintext.decode("utf-8"))
        self._pages = sorted(data["pages"], key=lambda p: p["date"])
        for page in self._pages:
            page.setdefault("highlights", [])
        self._key, self._salt = key, salt
        if not self._pages or self._pages[-1]["date"] != self._today:
            self._pages.append(
                {"date": self._today, "text": "", "highlights": []})
        self._index = len(self._pages) - 1
        self._set_state(STATE_UNLOCKED)
        self.pageCountChanged.emit()
        self.currentPageChanged.emit()
        self.highlightsChanged.emit()
        return True

    # ------------------------------------------- writing and highlights
    @Slot(str)
    def setTodayText(self, text: str) -> None:
        if not self._pages:
            return
        page = self._pages[-1]
        if page["date"] != self._today or page["text"] == text:
            return
        page["text"] = text
        self._autosave.start()

    @Slot(int, int)
    def toggleHighlight(self, start: int, end: int) -> None:
        if start >= end or not self._pages:
            return
        page = self._pages[self._index]
        overlapping = [
            h for h in page["highlights"] if h[0] < end and h[1] > start]
        if overlapping:
            page["highlights"] = [
                h for h in page["highlights"] if h not in overlapping]
        else:
            page["highlights"] = sorted(page["highlights"] + [[start, end]])
        self.highlightsChanged.emit()
        self._autosave.start()

    # --------------------------------------------------------- navigation
    @Slot()
    def goPrevious(self) -> None:
        if self._index > 0:
            self._index -= 1
            self.currentPageChanged.emit()
            self.highlightsChanged.emit()

    @Slot()
    def goNext(self) -> None:
        if self._index < len(self._pages) - 1:
            self._index += 1
            self.currentPageChanged.emit()
            self.highlightsChanged.emit()

    # -------------------------------------------------------- persistence
    @Slot()
    def saveNow(self) -> None:
        """Serialize on the caller thread (cheap snapshot), encrypt+write on the worker."""
        if self._state != STATE_UNLOCKED or self._corrupted:
            return
        payload = json.dumps(
            {"pages": self._pages}, ensure_ascii=False).encode("utf-8")
        self._executor.submit(
            self._write_encrypted, self._key, self._salt, payload)

    @Slot()
    def finalize(self) -> None:
        """Final synchronous save; connected to QGuiApplication.aboutToQuit."""
        self._autosave.stop()
        self._executor.shutdown(wait=True)
        if self._state == STATE_UNLOCKED and not self._corrupted:
            self._save_sync()

    def _save_sync(self) -> None:
        payload = json.dumps(
            {"pages": self._pages}, ensure_ascii=False).encode("utf-8")
        self._write_encrypted(self._key, self._salt, payload)

    def _write_encrypted(self, key: bytes, salt: bytes, payload: bytes) -> None:
        try:
            blob = crypto.encrypt(key, salt, payload)
            path = self._data_file
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(
                dir=path.parent, prefix=".diary-", suffix=".tmp")
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(blob)
                    f.flush()
                    os.fsync(f.fileno())
                if path.exists():
                    shutil.copy2(path, Path(str(path) + ".bak"))
                os.replace(tmp, path)
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
        except Exception as exc:  # never let the writer thread die silently
            self.saveFailed.emit(f"Falha ao salvar o diário: {exc}")

    def _set_state(self, state: str) -> None:
        if self._state != state:
            self._state = state
            self.stateChanged.emit()
