# Diário Antigo v1 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Aplicativo desktop de diário com visual de pergaminho antigo, uma página por dia, criptografado com AES-256-GCM, em PySide6 + QML.

**Architecture:** Backend Python mínimo (`crypto.py` puro + `DiaryStore(QObject)` exposto ao QML) sobre um único arquivo criptografado; toda a UI em QML com pergaminho 100% procedural (fragment shader). Autosave com debounce em thread de trabalho; escrita atômica com backup `.bak`.

**Tech Stack:** Python 3.12+ · PySide6 ≥ 6.7 · cryptography ≥ 42 · pytest · uv · PyInstaller.

**Spec:** `docs/superpowers/specs/2026-07-19-diario-antigo-design.md` — leia antes de executar qualquer tarefa.

## Global Constraints

- Python `>=3.12`; `PySide6>=6.7` (necessário: `TextArea.textDocument` exposto ao QML); `cryptography>=42`. Nenhuma outra dependência de runtime.
- Todo código (funções, classes, variáveis, commits) em **inglês**; todo texto exibido ao usuário em **português**.
- Criptografia exclusivamente AES-256-GCM + scrypt via biblioteca `cryptography`. **Nenhum texto em claro jamais toca o disco.**
- Uma página por data; somente a página de hoje é editável (destaques são a única mutação permitida em páginas passadas).
- Sem botões na UI do diário; navegação apenas por setas ← → e cliques nas bordas.
- Tinta: `#3a2418`; fonte do diário: Tangerine Bold; papel: `#c9a96b`→`#b8945a`.
- Rode tudo com `uv run …` (o ambiente é gerenciado pelo `uv`).
- Fora de escopo (não implemente): busca, exportação, nuvem, múltiplos diários, troca/recuperação de senha, edição de texto passado.

---

### Task 1: Project scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `src/diario/__init__.py`
- Create: `tests/test_smoke.py`

**Interfaces:**
- Produces: pacote `diario` importável; `uv run pytest` funcional; script `diario = "diario.main:main"` (o módulo `main` chega na Task 6).

- [ ] **Step 1: Write `pyproject.toml`**

```toml
[project]
name = "diario"
version = "0.1.0"
description = "Diário pessoal com visual de pergaminho antigo e criptografia AES-256"
requires-python = ">=3.12"
dependencies = [
    "PySide6>=6.7",
    "cryptography>=42",
]

[project.scripts]
diario = "diario.main:main"

[dependency-groups]
dev = ["pytest>=8"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/diario"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Write `.gitignore`**

```gitignore
__pycache__/
*.pyc
.venv/
.pytest_cache/
dist/
build/
uv.lock
```

- [ ] **Step 3: Write `src/diario/__init__.py`**

```python
"""Diário Antigo: encrypted parchment-styled personal diary."""
```

- [ ] **Step 4: Write `tests/test_smoke.py`**

```python
import diario


def test_package_imports():
    assert diario.__doc__
```

- [ ] **Step 5: Install and run the smoke test**

Run: `uv sync --all-groups && uv run pytest -v`
Expected: `1 passed` (o `uv sync` baixa PySide6, pode levar alguns minutos na primeira vez).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml .gitignore src/diario/__init__.py tests/test_smoke.py
git commit -m "chore: scaffold diario package with uv + pytest"
```

---

### Task 2: Crypto module (scrypt + AES-256-GCM)

**Files:**
- Create: `src/diario/crypto.py`
- Create: `tests/conftest.py`
- Test: `tests/test_crypto.py`

**Interfaces:**
- Produces (usado por `diary_store.py` e `scripts/make_fixture.py`):
  - `generate_salt() -> bytes` (16 bytes)
  - `derive_key(password: str, salt: bytes) -> bytes` (32 bytes, scrypt)
  - `encrypt(key: bytes, salt: bytes, plaintext: bytes) -> bytes` (blob completo com header)
  - `decrypt(key: bytes, blob: bytes) -> bytes` (levanta `DecryptionError` / `InvalidFileFormat`)
  - `extract_salt(blob: bytes) -> bytes`
  - exceções `InvalidFileFormat(Exception)`, `DecryptionError(Exception)`
  - constantes `MAGIC = b"DIAR"`, `VERSION = 1`, `SCRYPT_N` (monkeypatchável nos testes)

- [ ] **Step 1: Write `tests/conftest.py`** (scrypt rápido nos testes; app Qt para QObject/QTimer)

```python
import pytest
from PySide6.QtCore import QCoreApplication

from diario import crypto


@pytest.fixture(scope="session")
def qapp():
    return QCoreApplication.instance() or QCoreApplication([])


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    """Production SCRYPT_N (2**15) takes ~100ms per derivation; tests don't need that."""
    monkeypatch.setattr(crypto, "SCRYPT_N", 2**8)
```

- [ ] **Step 2: Write the failing tests `tests/test_crypto.py`**

```python
import pytest

from diario import crypto


def test_encrypt_decrypt_roundtrip():
    salt = crypto.generate_salt()
    key = crypto.derive_key("segredo", salt)
    blob = crypto.encrypt(key, salt, "querido diário".encode("utf-8"))
    assert crypto.decrypt(key, blob) == "querido diário".encode("utf-8")


def test_blob_starts_with_magic_and_version():
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blob = crypto.encrypt(key, salt, b"x")
    assert blob[:4] == b"DIAR"
    assert blob[4:6] == (1).to_bytes(2, "big")


def test_extract_salt_matches():
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blob = crypto.encrypt(key, salt, b"x")
    assert crypto.extract_salt(blob) == salt


def test_wrong_password_raises():
    salt = crypto.generate_salt()
    blob = crypto.encrypt(crypto.derive_key("certa", salt), salt, b"texto")
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt(crypto.derive_key("errada", salt), blob)


def test_tampered_blob_raises():
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blob = bytearray(crypto.encrypt(key, salt, b"texto"))
    blob[-1] ^= 0x01
    with pytest.raises(crypto.DecryptionError):
        crypto.decrypt(key, bytes(blob))


def test_bad_magic_raises():
    with pytest.raises(crypto.InvalidFileFormat):
        crypto.decrypt(b"k" * 32, b"NOPE" + b"\x00" * 60)


def test_unsupported_version_raises():
    with pytest.raises(crypto.InvalidFileFormat):
        crypto.decrypt(b"k" * 32, b"DIAR" + (99).to_bytes(2, "big") + b"\x00" * 60)


def test_truncated_blob_raises():
    with pytest.raises(crypto.InvalidFileFormat):
        crypto.extract_salt(b"DIAR\x00\x01curto")


def test_every_blob_is_unique():
    """Random nonce per call: same input must never produce the same blob."""
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    blobs = {crypto.encrypt(key, salt, b"a") for _ in range(50)}
    assert len(blobs) == 50
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_crypto.py -v`
Expected: FAIL/ERROR com `AttributeError: module 'diario.crypto' has no attribute ...` (ou `ModuleNotFoundError`).

- [ ] **Step 4: Write `src/diario/crypto.py`**

```python
"""Encryption primitives: scrypt key derivation + AES-256-GCM sealing.

Blob layout: MAGIC(4) | VERSION(2, big-endian) | salt(16) | nonce(12) | ciphertext+tag.
"""
from __future__ import annotations

import os
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"DIAR"
VERSION = 1
SALT_SIZE = 16
NONCE_SIZE = 12
KEY_SIZE = 32
GCM_TAG_SIZE = 16

# ~100ms on a modern desktop: deliberate cost against brute force.
SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 1

_HEADER = struct.Struct(">4sH")


class InvalidFileFormat(Exception):
    """The blob is not a diary file (bad magic/version or truncated)."""


class DecryptionError(Exception):
    """Wrong password or tampered file (GCM authentication failed)."""


def generate_salt() -> bytes:
    return os.urandom(SALT_SIZE)


def derive_key(password: str, salt: bytes) -> bytes:
    kdf = Scrypt(salt=salt, length=KEY_SIZE, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P)
    return kdf.derive(password.encode("utf-8"))


def encrypt(key: bytes, salt: bytes, plaintext: bytes) -> bytes:
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return _HEADER.pack(MAGIC, VERSION) + salt + nonce + ciphertext


def extract_salt(blob: bytes) -> bytes:
    _validate_header(blob)
    return blob[_HEADER.size:_HEADER.size + SALT_SIZE]


def decrypt(key: bytes, blob: bytes) -> bytes:
    _validate_header(blob)
    offset = _HEADER.size + SALT_SIZE
    nonce = blob[offset:offset + NONCE_SIZE]
    ciphertext = blob[offset + NONCE_SIZE:]
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, None)
    except InvalidTag as exc:
        raise DecryptionError("wrong password or corrupted file") from exc


def _validate_header(blob: bytes) -> None:
    if len(blob) < _HEADER.size + SALT_SIZE + NONCE_SIZE + GCM_TAG_SIZE:
        raise InvalidFileFormat("file too short")
    magic, version = _HEADER.unpack_from(blob)
    if magic != MAGIC:
        raise InvalidFileFormat("bad magic")
    if version != VERSION:
        raise InvalidFileFormat(f"unsupported version {version}")
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_crypto.py -v`
Expected: `9 passed`

- [ ] **Step 6: Commit**

```bash
git add src/diario/crypto.py tests/conftest.py tests/test_crypto.py
git commit -m "feat: add scrypt + AES-256-GCM crypto module"
```

---

### Task 3: DiaryStore core (create, unlock, atomic save, backup)

**Files:**
- Create: `src/diario/diary_store.py`
- Test: `tests/test_diary_store.py`

**Interfaces:**
- Consumes: `diario.crypto` (assinaturas da Task 2).
- Produces (usado pelo QML e pela Task 4):
  - `DiaryStore(QObject)` com `__init__(self, data_file: Path | None = None, parent=None)`
  - properties: `state: str` (`"first_run" | "locked" | "unlocked"`), `pageCount: int`, `currentIndex: int`, `currentDate: str` (pt-BR por extenso), `currentText: str`, `currentIsToday: bool`, `currentHighlights: list`
  - slots: `createPassword(str) -> bool`, `unlock(str) -> bool`, `saveNow()`
  - signals: `stateChanged`, `pageCountChanged`, `currentPageChanged`, `highlightsChanged`, `errorOccurred(str)`, `saveFailed(str)`
  - internos usados pela Task 4/testes: `_pages`, `_index`, `_today`, `_autosave` (QTimer), `_executor`, `_save_sync()`, `_write_encrypted(key, salt, payload)`
  - módulo: `_today_iso() -> str` (monkeypatchável), `default_data_file() -> Path`, `AUTOSAVE_DEBOUNCE_MS = 2000`, `CORRUPTED_MESSAGE`

- [ ] **Step 1: Write the failing tests `tests/test_diary_store.py`**

```python
import pytest

from diario.diary_store import DiaryStore


@pytest.fixture
def store(tmp_path, qapp):
    return DiaryStore(data_file=tmp_path / "diary.enc")


def test_initial_state_without_file_is_first_run(store):
    assert store.state == "first_run"


def test_initial_state_with_file_is_locked(tmp_path, qapp):
    (tmp_path / "diary.enc").write_bytes(b"whatever")
    assert DiaryStore(data_file=tmp_path / "diary.enc").state == "locked"


def test_create_password_writes_encrypted_file(store, tmp_path):
    assert store.createPassword("segredo") is True
    raw = (tmp_path / "diary.enc").read_bytes()
    assert raw[:4] == b"DIAR"
    assert b"pages" not in raw  # no plaintext JSON on disk
    assert store.state == "unlocked"
    assert store.pageCount == 1
    assert store.currentIsToday is True


def test_create_password_rejects_empty(store):
    errors = []
    store.errorOccurred.connect(errors.append)
    assert store.createPassword("") is False
    assert errors == ["A senha não pode ser vazia"]
    assert store.state == "first_run"


def test_unlock_roundtrip(tmp_path, qapp):
    first = DiaryStore(data_file=tmp_path / "diary.enc")
    first.createPassword("segredo")
    first._pages[0]["text"] = "hoje escrevi"
    first._save_sync()

    second = DiaryStore(data_file=tmp_path / "diary.enc")
    assert second.state == "locked"
    assert second.unlock("segredo") is True
    assert second.state == "unlocked"
    assert second.currentText == "hoje escrevi"


def test_unlock_wrong_password_emits_error(tmp_path, qapp):
    DiaryStore(data_file=tmp_path / "diary.enc").createPassword("certa")
    second = DiaryStore(data_file=tmp_path / "diary.enc")
    errors = []
    second.errorOccurred.connect(errors.append)
    assert second.unlock("errada") is False
    assert errors == ["Senha incorreta"]
    assert second.state == "locked"


def test_corrupted_file_refuses_overwrite(tmp_path, qapp):
    path = tmp_path / "diary.enc"
    path.write_bytes(b"NOPE" + b"\x00" * 100)
    s = DiaryStore(data_file=path)
    errors = []
    s.errorOccurred.connect(errors.append)
    assert s.unlock("qualquer") is False
    assert "corrompido" in errors[0]
    before = path.read_bytes()
    s.saveNow()
    s._executor.shutdown(wait=True)
    assert path.read_bytes() == before


def test_backup_rotation(tmp_path, qapp):
    s = DiaryStore(data_file=tmp_path / "diary.enc")
    s.createPassword("segredo")
    v1 = (tmp_path / "diary.enc").read_bytes()
    s._pages[0]["text"] = "mais texto"
    s._save_sync()
    assert (tmp_path / "diary.enc.bak").read_bytes() == v1


def test_current_date_is_formatted_in_portuguese(tmp_path, qapp, monkeypatch):
    from diario import diary_store as mod
    monkeypatch.setattr(mod, "_today_iso", lambda: "2026-07-20")
    s = DiaryStore(data_file=tmp_path / "diary.enc")
    s.createPassword("s")
    assert s.currentDate == "20 de julho de 2026"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_diary_store.py -v`
Expected: ERROR `ModuleNotFoundError: No module named 'diario.diary_store'`

- [ ] **Step 3: Write `src/diario/diary_store.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_diary_store.py -v`
Expected: `9 passed`

- [ ] **Step 5: Run the whole suite**

Run: `uv run pytest -v`
Expected: todos passam (smoke + crypto + diary_store).

- [ ] **Step 6: Commit**

```bash
git add src/diario/diary_store.py tests/test_diary_store.py
git commit -m "feat: add DiaryStore with create/unlock, atomic save and backup"
```

---

### Task 4: DiaryStore — writing, navigation, highlights, autosave

**Files:**
- Modify: `src/diario/diary_store.py` (adicionar métodos à classe `DiaryStore`)
- Modify: `tests/test_diary_store.py` (acrescentar testes ao final)

**Interfaces:**
- Consumes: internos da Task 3 (`_pages`, `_index`, `_today`, `_autosave`, `_executor`, `_save_sync`).
- Produces (usado pelo QML):
  - slots: `setTodayText(str)`, `toggleHighlight(int, int)`, `goPrevious()`, `goNext()`, `finalize()`

- [ ] **Step 1: Append the failing tests to `tests/test_diary_store.py`**

```python
def _two_day_diary(tmp_path, monkeypatch):
    """Builds a diary with one past page ("2026-07-18") and reopens it "today"."""
    from diario import diary_store as mod
    path = tmp_path / "diary.enc"
    monkeypatch.setattr(mod, "_today_iso", lambda: "2026-07-18")
    s1 = DiaryStore(data_file=path)
    s1.createPassword("s")
    s1.setTodayText("página do passado")
    s1.finalize()
    monkeypatch.setattr(mod, "_today_iso", lambda: "2026-07-20")
    s2 = DiaryStore(data_file=path)
    assert s2.unlock("s") is True
    return s2


def test_today_page_is_appended_on_unlock(tmp_path, qapp, monkeypatch):
    s = _two_day_diary(tmp_path, monkeypatch)
    assert s.pageCount == 2
    assert s.currentIsToday is True
    assert s.currentText == ""


def test_set_today_text_never_touches_past_pages(tmp_path, qapp, monkeypatch):
    s = _two_day_diary(tmp_path, monkeypatch)
    s.setTodayText("página de hoje")
    s.goPrevious()
    assert s.currentText == "página do passado"
    assert s.currentIsToday is False
    s.goNext()
    assert s.currentText == "página de hoje"


def test_navigation_stops_at_bounds(tmp_path, qapp, monkeypatch):
    s = _two_day_diary(tmp_path, monkeypatch)
    assert s.currentIndex == 1
    s.goNext()
    assert s.currentIndex == 1
    s.goPrevious()
    assert s.currentIndex == 0
    s.goPrevious()
    assert s.currentIndex == 0


def test_toggle_highlight_add_then_remove(store):
    store.createPassword("s")
    store.setTodayText("uma frase memorável")
    store.toggleHighlight(4, 10)
    assert store.currentHighlights == [[4, 10]]
    store.toggleHighlight(6, 8)  # overlaps the existing one -> removes it
    assert store.currentHighlights == []


def test_toggle_highlight_ignores_empty_selection(store):
    store.createPassword("s")
    store.toggleHighlight(5, 5)
    store.toggleHighlight(7, 3)
    assert store.currentHighlights == []


def test_highlights_allowed_on_past_pages(tmp_path, qapp, monkeypatch):
    s = _two_day_diary(tmp_path, monkeypatch)
    s.goPrevious()
    s.toggleHighlight(0, 6)
    assert s.currentHighlights == [[0, 6]]


def test_set_today_text_arms_autosave_debounce(store):
    store.createPassword("s")
    assert store._autosave.isActive() is False
    store.setTodayText("olá")
    assert store._autosave.isActive() is True
    assert store._autosave.interval() == 2000


def test_finalize_persists_everything(tmp_path, qapp):
    s = DiaryStore(data_file=tmp_path / "diary.enc")
    s.createPassword("s")
    s.setTodayText("texto final")
    s.toggleHighlight(0, 5)
    s.finalize()
    s2 = DiaryStore(data_file=tmp_path / "diary.enc")
    assert s2.unlock("s") is True
    assert s2.currentText == "texto final"
    assert s2.currentHighlights == [[0, 5]]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_diary_store.py -v`
Expected: os testes novos falham com `AttributeError` (`setTodayText`/`finalize` não existem); os 9 da Task 3 continuam passando.

- [ ] **Step 3: Add the methods to `DiaryStore`** (inserir dentro da classe, entre o bloco "password lifecycle" e o bloco "persistence")

```python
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
```

E adicionar ao final do bloco "persistence" (depois de `saveNow`):

```python
    @Slot()
    def finalize(self) -> None:
        """Final synchronous save; connected to QGuiApplication.aboutToQuit."""
        self._autosave.stop()
        if self._state == STATE_UNLOCKED and not self._corrupted:
            self._save_sync()
        self._executor.shutdown(wait=True)
```

- [ ] **Step 4: Run the whole suite**

Run: `uv run pytest -v`
Expected: todos passam (`19 passed` no total: 1 smoke + 9 crypto + 9 + 9 diary_store... conte o que aparecer; nenhum FAIL).

- [ ] **Step 5: Commit**

```bash
git add src/diario/diary_store.py tests/test_diary_store.py
git commit -m "feat: add writing, navigation, highlights and autosave to DiaryStore"
```

---

### Task 5: Assets (Tangerine fonts + ukiyo-e backgrounds)

**Files:**
- Create: `src/diario/assets/Tangerine-Regular.ttf`
- Create: `src/diario/assets/Tangerine-Bold.ttf`
- Create: `src/diario/assets/OFL.txt`
- Create: `src/diario/assets/register_bg.jpg`
- Create: `src/diario/assets/unlock_bg.jpg`
- Create: `src/diario/assets/ART_SOURCES.md`

**Interfaces:**
- Produces: arquivos usados por `main.py` (fontes) e `PasswordScroll.qml` (`../assets/register_bg.jpg`, `../assets/unlock_bg.jpg`).

- [ ] **Step 1: Download the fonts (SIL OFL license)**

```bash
mkdir -p src/diario/assets
curl -sL -o src/diario/assets/Tangerine-Regular.ttf "https://github.com/google/fonts/raw/main/ofl/tangerine/Tangerine-Regular.ttf"
curl -sL -o src/diario/assets/Tangerine-Bold.ttf "https://github.com/google/fonts/raw/main/ofl/tangerine/Tangerine-Bold.ttf"
curl -sL -o src/diario/assets/OFL.txt "https://github.com/google/fonts/raw/main/ofl/tangerine/OFL.txt"
```

- [ ] **Step 2: Download the public-domain prints**

`unlock_bg.jpg` (desbloqueio): Utagawa Kuniyoshi, *Tokuda Magodayū Shigemori* (série Taiheiki eiyūden), cópia do British Museum via Wikimedia Commons, 1096×1600.
`register_bg.jpg` (cadastro): Torii Kiyobei (Kiyomasu II), dama lendo um pergaminho — versão colorida à mão escolhida pelo usuário.

```bash
curl -sL -o src/diario/assets/unlock_bg.jpg "https://upload.wikimedia.org/wikipedia/commons/7/78/No._37_Tokuda_Magodayu_Shigemori_%E5%BE%B3%E7%94%B0%E5%AD%AB%E5%A4%AA%E5%A4%AB%E9%87%8D%E7%9B%9B_%28BM_2008%2C3037.15237%29.jpg"
curl -sL -o src/diario/assets/register_bg.jpg "https://static.wixstatic.com/media/b21da2_53e3ea4176f64e6d8d091638213e2822~mv2.jpg/v1/fill/w_980,h_1416,al_c,q_85,usm_0.66_1.00_0.01,enc_avif,quality_auto/b21da2_53e3ea4176f64e6d8d091638213e2822~mv2.jpg"
```

- [ ] **Step 3: Verify the downloads**

Run: `file src/diario/assets/*.ttf src/diario/assets/*.jpg`
Expected: dois `TrueType Font data` (Tangerine) e dois `JPEG image data` (unlock ~1096x1600, register ~980x1416). Se o download do `register_bg.jpg` falhar (host de blog), use a alternativa monocromática em alta resolução da Library of Congress: `curl -sL -o src/diario/assets/register_bg.jpg "https://commons.wikimedia.org/wiki/Special:FilePath/Reading%20a%20love%20letter%20LCCN2008680284.jpg?width=1600"`.

- [ ] **Step 4: Write `src/diario/assets/ART_SOURCES.md`**

```markdown
# Asset provenance

- `Tangerine-Regular.ttf`, `Tangerine-Bold.ttf` — Tangerine, by Toshi Omagari.
  SIL Open Font License 1.1 (see `OFL.txt`). Source: google/fonts repository.
- `unlock_bg.jpg` — Utagawa Kuniyoshi, *Tokuda Magodayū Shigemori* (series
  "Taiheiki eiyūden", ~1848). Public domain. British Museum copy, via
  Wikimedia Commons: File:No. 37 Tokuda Magodayu Shigemori 徳田孫太夫重盛
  (BM 2008,3037.15237).jpg
- `register_bg.jpg` — Torii Kiyobei (Kiyomasu II), lady reading a scroll
  (Edo period, hand-colored print). Public domain artwork. A high-resolution
  monochrome scan of the same print exists at the Library of Congress
  (Wikimedia Commons: File:Reading a love letter LCCN2008680284.jpg, 4363×7629)
  and is a drop-in replacement.
```

- [ ] **Step 5: Commit**

```bash
git add src/diario/assets/
git commit -m "chore: add Tangerine fonts and public-domain ukiyo-e backgrounds"
```

---

### Task 6: App bootstrap (main.py, single instance, fonts, QML shell)

**Files:**
- Create: `src/diario/main.py`
- Create: `src/diario/qml/Main.qml`

**Interfaces:**
- Consumes: `DiaryStore` (Tasks 3–4), fontes em `src/diario/assets/` (Task 5).
- Produces: entrypoint `main() -> int`; context property `store` disponível em todo QML; `Main.qml` com `Loader` trocando de tela pelo `store.state`; fontes "Tangerine" registradas; `app.aboutToQuit` → `store.finalize`.

- [ ] **Step 1: Write `src/diario/main.py`**

```python
"""Application entry point."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QLockFile, QStandardPaths, QUrl
from PySide6.QtGui import QFontDatabase
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtWidgets import QApplication, QMessageBox

# Absolute imports: under PyInstaller this file runs as a top-level script,
# where relative imports have no parent package.
from diario.diary_store import DiaryStore

ASSETS_DIR = Path(__file__).parent / "assets"
QML_DIR = Path(__file__).parent / "qml"


def main() -> int:
    QApplication.setApplicationName("DiarioAntigo")
    QApplication.setOrganizationName("DiarioAntigo")
    app = QApplication(sys.argv)

    lock_dir = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.TempLocation)
    lock = QLockFile(str(Path(lock_dir) / "diario-antigo.lock"))
    if not lock.tryLock(0):
        message = "O Diário Antigo já está aberto em outra janela."
        sys.stderr.write(message + "\n")
        QMessageBox.warning(None, "Diário Antigo", message)
        return 1

    for font_file in ("Tangerine-Regular.ttf", "Tangerine-Bold.ttf"):
        QFontDatabase.addApplicationFont(str(ASSETS_DIR / font_file))

    store = DiaryStore()
    app.aboutToQuit.connect(store.finalize)

    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("store", store)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 2: Write the shell `src/diario/qml/Main.qml`** (telas reais chegam nas Tasks 8–9; por ora, placeholders que exibem o estado)

```qml
import QtQuick

Window {
    id: root
    width: 1000
    height: 800
    minimumWidth: 640
    minimumHeight: 480
    visible: true
    title: "Diário Antigo"
    color: "#241a10"

    Loader {
        id: screen
        anchors.fill: parent
        sourceComponent: store.state === "unlocked" ? diaryPlaceholder
                                                    : passwordPlaceholder
    }

    Component {
        id: passwordPlaceholder
        Rectangle {
            color: "#241a10"
            Text {
                anchors.centerIn: parent
                text: "senha (" + store.state + ")"
                color: "#c9a96b"
            }
        }
    }

    Component {
        id: diaryPlaceholder
        Rectangle {
            color: "#241a10"
            Text {
                anchors.centerIn: parent
                text: "diário — " + store.currentDate
                color: "#c9a96b"
            }
        }
    }
}
```

- [ ] **Step 3: Headless smoke check**

Run: `QT_QPA_PLATFORM=offscreen timeout 5 uv run diario; echo "exit=$?"`
Expected: `exit=124` (o app ficou vivo até o timeout matar) e **nenhuma** linha de erro QML (`qrc:/… error`, `TypeError`, `ReferenceError`) no stderr.

- [ ] **Step 4: Second-instance check**

Run: `QT_QPA_PLATFORM=offscreen uv run diario & sleep 2 && QT_QPA_PLATFORM=offscreen timeout 5 uv run diario 2>&1 | grep -c "já está aberto"; kill %1`
Expected: imprime `1` (a segunda instância detectou o lock e avisou; headless, o QMessageBox modal fica aberto até o timeout matar — em uso normal o usuário fecha o aviso e o app sai com código 1).

- [ ] **Step 5: Commit**

```bash
git add src/diario/main.py src/diario/qml/Main.qml
git commit -m "feat: add app bootstrap with single-instance lock and QML shell"
```

---

### Task 7: Procedural parchment (shader + Parchment.qml)

**Files:**
- Create: `src/diario/shaders/parchment.frag`
- Create: `src/diario/qml/parchment.frag.qsb` (gerado, commitado)
- Create: `src/diario/qml/Parchment.qml`

**Interfaces:**
- Produces: componente `Parchment` com propriedades `horizontal: bool` (default `false`), `rollerSize: int` e `readonly property Item contentArea` (área útil do papel, onde consumidores ancoram conteúdo). Usado pelas Tasks 8 e 9.

- [ ] **Step 1: Write `src/diario/shaders/parchment.frag`**

```glsl
#version 440
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
};

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
}

float noise(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
               mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x),
               u.y);
}

float fbm(vec2 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 5; i++) {
        v += a * noise(p);
        p *= 2.0;
        a *= 0.5;
    }
    return v;
}

void main() {
    vec2 uv = qt_TexCoord0;

    // Wobbly torn side edges.
    float wobble = 0.012 * sin(uv.y * 40.0 + fbm(vec2(uv.y * 6.0, 0.0)) * 8.0);
    if (uv.x < 0.015 + wobble || uv.x > 0.985 + wobble) {
        fragColor = vec4(0.0);
        return;
    }

    vec3 light = vec3(0.788, 0.663, 0.420);  // #c9a96b
    vec3 dark = vec3(0.722, 0.580, 0.353);   // #b8945a

    float grain = fbm(uv * vec2(90.0, 60.0));   // paper fiber
    float stains = fbm(uv * 3.5);               // large-scale aging
    vec3 col = mix(light, dark, stains * 0.9);
    col -= 0.06 * grain;

    float blotch = smoothstep(0.55, 0.75, fbm(uv * 5.0 + 13.7));
    col = mix(col, dark * 0.82, blotch * 0.35);

    float d = distance(uv, vec2(0.5));
    col *= 1.0 - 0.35 * smoothstep(0.25, 0.75, d);

    fragColor = vec4(col, 1.0) * qt_Opacity;
}
```

- [ ] **Step 2: Compile the shader with qsb**

```bash
uv run pyside6-qsb --glsl "100 es,120,150" --hlsl 50 --msl 12 \
    -o src/diario/qml/parchment.frag.qsb src/diario/shaders/parchment.frag
```

Run: `file src/diario/qml/parchment.frag.qsb`
Expected: arquivo binário criado (qsb não reporta nada em caso de sucesso).

- [ ] **Step 3: Write `src/diario/qml/Parchment.qml`**

```qml
import QtQuick

Item {
    id: root
    width: 600
    height: 760

    property bool horizontal: false
    property int rollerSize: 46
    readonly property Item contentArea: content

    // Drop shadow on the desk.
    Rectangle {
        x: paper.x + 8
        y: paper.y + 10
        width: paper.width
        height: paper.height
        radius: 8
        color: "#55000000"
    }

    ShaderEffect {
        id: paper
        anchors.fill: parent
        anchors.topMargin: root.horizontal ? 0 : root.rollerSize / 2
        anchors.bottomMargin: root.horizontal ? 0 : root.rollerSize / 2
        anchors.leftMargin: root.horizontal ? root.rollerSize / 2 : 0
        anchors.rightMargin: root.horizontal ? root.rollerSize / 2 : 0
        fragmentShader: "parchment.frag.qsb"
    }

    component Roller: Rectangle {
        radius: root.rollerSize / 2
        gradient: Gradient {
            orientation: root.horizontal ? Gradient.Horizontal
                                         : Gradient.Vertical
            GradientStop { position: 0.0; color: "#a8874e" }
            GradientStop { position: 0.35; color: "#d9bc82" }
            GradientStop { position: 0.65; color: "#8a6b3c" }
            GradientStop { position: 1.0; color: "#5e4726" }
        }
    }

    Roller {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: root.horizontal ? undefined : parent.right
        anchors.bottom: root.horizontal ? parent.bottom : undefined
        width: root.horizontal ? root.rollerSize : undefined
        height: root.horizontal ? undefined : root.rollerSize
    }

    Roller {
        anchors.bottom: parent.bottom
        anchors.right: parent.right
        anchors.left: root.horizontal ? undefined : parent.left
        anchors.top: root.horizontal ? parent.top : undefined
        width: root.horizontal ? root.rollerSize : undefined
        height: root.horizontal ? undefined : root.rollerSize
    }

    Item {
        id: content
        anchors.fill: paper
        anchors.margins: 34
        anchors.topMargin: root.horizontal ? 24 : 42
        anchors.bottomMargin: root.horizontal ? 24 : 42
    }
}
```

- [ ] **Step 4: Visual check**

Run: `uv run pyside6-qml src/diario/qml/Parchment.qml`
Expected: janela com o pergaminho vertical — papel envelhecido amarelado com manchas, fibra e vinheta, bordas laterais onduladas, rolos cilíndricos no topo e na base, sombra na mesa. Feche a janela.

- [ ] **Step 5: Commit**

```bash
git add src/diario/shaders/parchment.frag src/diario/qml/parchment.frag.qsb src/diario/qml/Parchment.qml
git commit -m "feat: add procedural parchment component with fbm shader"
```

---

### Task 8: Password screens (PasswordScroll.qml)

**Files:**
- Create: `src/diario/qml/PasswordScroll.qml`
- Modify: `src/diario/qml/Main.qml` (trocar o placeholder de senha pelo componente real)

**Interfaces:**
- Consumes: `Parchment` (`horizontal`, `contentArea`); `store` (`state`, `createPassword(str)`, `unlock(str)`, `errorOccurred(str)`); imagens `../assets/register_bg.jpg` e `../assets/unlock_bg.jpg`.
- Produces: tela completa de cadastro (primeira execução) e desbloqueio.

- [ ] **Step 1: Write `src/diario/qml/PasswordScroll.qml`**

```qml
import QtQuick
import QtQuick.Controls.Basic

Item {
    id: root
    readonly property bool registering: store.state === "first_run"
    property string errorText: ""

    Image {
        anchors.fill: parent
        source: root.registering ? "../assets/register_bg.jpg"
                                 : "../assets/unlock_bg.jpg"
        fillMode: Image.PreserveAspectCrop
    }

    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: 0.45
    }

    component InkField: TextField {
        echoMode: TextField.Password
        horizontalAlignment: TextInput.AlignHCenter
        width: 260
        font.pixelSize: 18
        color: "#3a2418"
        background: Rectangle {
            color: "#30ffffff"
            border.color: "#3a2418"
            border.width: 1
            radius: 4
        }
        onAccepted: root.submit()
    }

    Parchment {
        id: scroll
        horizontal: true
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.62, 560)
        height: root.registering ? 400 : 280

        transform: Translate { id: shakeShift }

        SequentialAnimation {
            id: shake
            loops: 2
            NumberAnimation { target: shakeShift; property: "x"; from: 0; to: -10; duration: 40 }
            NumberAnimation { target: shakeShift; property: "x"; from: -10; to: 10; duration: 80 }
            NumberAnimation { target: shakeShift; property: "x"; from: 10; to: 0; duration: 40 }
        }

        Column {
            parent: scroll.contentArea
            anchors.centerIn: parent
            spacing: 10

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Diário Antigo"
                font.family: "Tangerine"
                font.bold: true
                font.pixelSize: 44
                color: "#3a2418"
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.registering ? "Crie a senha do seu diário"
                                       : "Informe a senha"
                font.family: "Tangerine"
                font.bold: true
                font.pixelSize: 28
                color: "#3a2418"
            }

            InkField {
                id: password
                anchors.horizontalCenter: parent.horizontalCenter
                focus: true
            }

            InkField {
                id: confirmation
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.registering
                placeholderText: "confirme a senha"
                placeholderTextColor: "#803a2418"
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.registering
                width: 280
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                text: "Não há recuperação. Se esquecer a senha, "
                      + "o diário estará perdido para sempre."
                font.pixelSize: 12
                color: "#5e4726"
            }

            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                visible: root.errorText !== ""
                width: 280
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                text: root.errorText
                font.pixelSize: 13
                font.bold: true
                color: "#7a1f1f"
            }
        }
    }

    Connections {
        target: store
        function onErrorOccurred(message) {
            root.errorText = message
            password.text = ""
            confirmation.text = ""
            password.forceActiveFocus()
            shake.restart()
        }
    }

    function submit() {
        errorText = ""
        if (registering) {
            if (password.text !== confirmation.text) {
                errorText = "As senhas não coincidem"
                confirmation.text = ""
                shake.restart()
                return
            }
            store.createPassword(password.text)
        } else {
            store.unlock(password.text)
        }
    }
}
```

- [ ] **Step 2: Wire it into `Main.qml`** — substituir o `Component` `passwordPlaceholder` e o `sourceComponent` do `Loader`:

No `Loader`, trocar:

```qml
        sourceComponent: store.state === "unlocked" ? diaryPlaceholder
                                                    : passwordPlaceholder
```

por:

```qml
        sourceComponent: store.state === "unlocked" ? diaryPlaceholder
                                                    : passwordScreen
```

Remover o `Component { id: passwordPlaceholder … }` inteiro e adicionar no lugar:

```qml
    Component {
        id: passwordScreen
        PasswordScroll {}
    }
```

- [ ] **Step 3: Manual check — register flow**

Run: `rm -rf ~/.local/share/DiarioAntigo && uv run diario`
Expected: fundo com a gravura da dama lendo o pergaminho (escurecida), mini pergaminho horizontal com título "Diário Antigo" em Tangerine, dois campos de senha mascarados (●) e o aviso de não-recuperação. Teste: senhas diferentes → mensagem "As senhas não coincidem" + tremida; senha vazia → "A senha não pode ser vazia"; senhas iguais → tela troca para o placeholder do diário com a data de hoje. Feche.

- [ ] **Step 4: Manual check — unlock flow**

Run: `uv run diario`
Expected: agora o fundo é a gravura do samurai. Senha errada → "Senha incorreta" + tremida + campo limpo. Senha certa → placeholder do diário. Feche.

- [ ] **Step 5: Commit**

```bash
git add src/diario/qml/PasswordScroll.qml src/diario/qml/Main.qml
git commit -m "feat: add register/unlock password screens with ukiyo-e backgrounds"
```

---

### Task 9: Diary page (DiaryPage.qml — text, navigation, transitions)

**Files:**
- Create: `src/diario/qml/DiaryPage.qml`
- Modify: `src/diario/qml/Main.qml` (trocar o placeholder do diário pelo componente real)

**Interfaces:**
- Consumes: `Parchment` (`contentArea`); `store` (`currentDate`, `currentText`, `currentIsToday`, `currentIndex`, `pageCount`, `setTodayText(str)`, `goPrevious()`, `goNext()`, `currentPageChanged`, `saveFailed(str)`).
- Produces: página do diário completa; expõe `property alias editor: editor` (a Task 10 anexa o marcador de destaques e o atalho `Ctrl+M` a este `TextArea`).

- [ ] **Step 1: Write `src/diario/qml/DiaryPage.qml`**

```qml
import QtQuick
import QtQuick.Controls.Basic

Item {
    id: page
    property alias editor: editor

    // Desk background.
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#3a2b1a" }
            GradientStop { position: 1.0; color: "#241a10" }
        }
    }

    Parchment {
        id: parchment
        anchors.centerIn: parent
        width: Math.min(parent.width * 0.7, 760)
        height: parent.height * 0.95
    }

    Column {
        id: pageContent
        parent: parchment.contentArea
        anchors.fill: parent
        spacing: 6

        Text {
            anchors.horizontalCenter: parent.horizontalCenter
            text: store.currentDate
            font.family: "Tangerine"
            font.bold: true
            font.pixelSize: 44
            color: "#3a2418"
        }

        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            width: parent.width * 0.5
            height: 1
            color: "#803a2418"
        }

        Flickable {
            id: flick
            width: parent.width
            height: parent.height - y
            contentWidth: width
            contentHeight: editor.contentHeight + 20
            clip: true
            boundsBehavior: Flickable.StopAtBounds

            TextArea.flickable: TextArea {
                id: editor
                readOnly: !store.currentIsToday
                wrapMode: TextArea.Wrap
                font.family: "Tangerine"
                font.bold: true
                font.pixelSize: 30
                color: "#3a2418"
                selectionColor: "#805e4726"
                selectedTextColor: "#f0e2c4"
                selectByMouse: true
                persistentSelection: true
                background: null
                Component.onCompleted: text = store.currentText
                onTextChanged: if (!readOnly) store.setTodayText(text)
            }
        }
    }

    // Fade-and-slide page turn.
    SequentialAnimation {
        id: turnAnim
        NumberAnimation {
            target: pageContent; property: "opacity"
            from: 1; to: 0; duration: 100
        }
        ScriptAction { script: editor.text = store.currentText }
        NumberAnimation {
            target: pageContent; property: "opacity"
            from: 0; to: 1; duration: 150
        }
    }

    Connections {
        target: store
        function onCurrentPageChanged() { turnAnim.restart() }
        function onSaveFailed(message) {
            toastText.text = message
            toast.restart()
        }
    }

    component EdgeZone: MouseArea {
        width: 80
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        hoverEnabled: true
        cursorShape: enabled ? Qt.PointingHandCursor : Qt.ArrowCursor
        property alias glyph: indicator.text
        Text {
            id: indicator
            anchors.centerIn: parent
            font.pixelSize: 42
            color: "#c9a96b"
            opacity: parent.containsMouse && parent.enabled ? 0.7 : 0
            Behavior on opacity { NumberAnimation { duration: 150 } }
        }
    }

    EdgeZone {
        anchors.left: parent.left
        glyph: "❮"
        enabled: store.currentIndex > 0
        onClicked: store.goPrevious()
    }

    EdgeZone {
        anchors.right: parent.right
        glyph: "❯"
        enabled: store.currentIndex < store.pageCount - 1
        onClicked: store.goNext()
    }

    // Arrow keys turn pages whenever the cursor is not busy editing today's
    // page (read-only pages: always; today's page: after Escape unfocuses).
    Shortcut {
        sequence: "Left"
        enabled: editor.readOnly || !editor.activeFocus
        onActivated: store.goPrevious()
    }

    Shortcut {
        sequence: "Right"
        enabled: editor.readOnly || !editor.activeFocus
        onActivated: store.goNext()
    }

    Shortcut {
        sequence: "Escape"
        enabled: editor.activeFocus
        onActivated: page.forceActiveFocus()
    }

    // Discreet save-failure toast.
    Text {
        id: toastText
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 12
        color: "#c9a96b"
        font.pixelSize: 14
        opacity: 0
    }

    SequentialAnimation {
        id: toast
        NumberAnimation { target: toastText; property: "opacity"; to: 0.9; duration: 200 }
        PauseAnimation { duration: 6000 }
        NumberAnimation { target: toastText; property: "opacity"; to: 0; duration: 600 }
    }
}
```

- [ ] **Step 2: Wire it into `Main.qml`** — remover o `Component { id: diaryPlaceholder … }` inteiro e adicionar no lugar:

```qml
    Component {
        id: diaryPage
        DiaryPage {}
    }
```

E no `Loader`, trocar `diaryPlaceholder` por `diaryPage`:

```qml
        sourceComponent: store.state === "unlocked" ? diaryPage
                                                    : passwordScreen
```

- [ ] **Step 3: Manual check — writing and autosave**

Run: `uv run diario` (desbloqueie)
Expected: pergaminho central com a data de hoje por extenso em Tangerine, filete abaixo, cursor pronto para escrever em Tangerine Bold 30px sépia. Escreva algumas linhas; espere ~3s; feche o app **pelo X da janela** e reabra: o texto está lá (autosave + finalize funcionando).

- [ ] **Step 4: Manual check — navigation**

Para testar com um dia passado sem esperar até amanhã, reescreva a data da
última página para ontem (rode na raiz do repositório):

```bash
uv run python - <<'EOF'
import datetime, json
from pathlib import Path
from diario import crypto

path = Path.home() / ".local/share/DiarioAntigo/diary.enc"
password = input("senha: ")
blob = path.read_bytes()
salt = crypto.extract_salt(blob)
key = crypto.derive_key(password, salt)
data = json.loads(crypto.decrypt(key, blob))
yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
data["pages"][-1]["date"] = yesterday
path.write_bytes(crypto.encrypt(key, salt, json.dumps(data).encode()))
print("ok")
EOF
uv run diario
```

Expected: abre na página de hoje (vazia). Pairar o mouse na borda esquerda mostra "❮"; clique → página de ontem (somente leitura: digitar não altera nada), com transição de esmaecer/deslizar. Seta → volta para hoje. Na página de ontem as setas ← → funcionam direto; na página de hoje, `Esc` solta o foco do texto e as setas passam a virar páginas. Bordas param nos limites (primeira/última página).

- [ ] **Step 5: Commit**

```bash
git add src/diario/qml/DiaryPage.qml src/diario/qml/Main.qml
git commit -m "feat: add diary page with parchment, navigation and page transitions"
```

---

### Task 10: Highlights (HighlightMarker + Ctrl+M)

**Files:**
- Create: `src/diario/highlight_marker.py`
- Modify: `src/diario/main.py` (registrar o tipo QML)
- Modify: `src/diario/qml/DiaryPage.qml` (anexar marcador + atalho)
- Modify: `tests/conftest.py` (QGuiApplication offscreen — QTextDocument exige GUI app)
- Test: `tests/test_highlight_marker.py`

**Interfaces:**
- Consumes: `store.currentHighlights`, `store.toggleHighlight(int, int)` (Task 4); `editor` (Task 9). Requer `TextArea.textDocument` (PySide6 ≥ 6.7).
- Produces: tipo QML `HighlightMarker` (módulo `Diario 1.0`) com propriedades `document: QQuickTextDocument` e `ranges: list`; método interno `attach(QTextDocument)` (usado nos testes).

- [ ] **Step 1: Update `tests/conftest.py`** — trocar o fixture `qapp` para GUI offscreen (o resto do arquivo permanece):

```python
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtGui import QGuiApplication

from diario import crypto


@pytest.fixture(scope="session")
def qapp():
    return QGuiApplication.instance() or QGuiApplication([])


@pytest.fixture(autouse=True)
def fast_scrypt(monkeypatch):
    """Production SCRYPT_N (2**15) takes ~100ms per derivation; tests don't need that."""
    monkeypatch.setattr(crypto, "SCRYPT_N", 2**8)
```

- [ ] **Step 2: Write the failing tests `tests/test_highlight_marker.py`**

```python
from PySide6.QtGui import QTextCharFormat, QTextDocument

from diario.highlight_marker import HighlightMarker


def _underlined_spans(doc):
    """Returns [(block_number, start_in_block, length)] of wave-underlined runs."""
    spans = []
    block = doc.firstBlock()
    while block.isValid():
        for fr in block.layout().formats():
            style = fr.format.underlineStyle()
            if style == QTextCharFormat.UnderlineStyle.WaveUnderline:
                spans.append((block.blockNumber(), fr.start, fr.length))
        block = block.next()
    return spans


def test_single_block_highlight(qapp):
    doc = QTextDocument("uma frase memorável")
    marker = HighlightMarker()
    marker.attach(doc)
    marker.ranges = [[4, 10]]
    assert _underlined_spans(doc) == [(0, 4, 6)]


def test_highlight_spanning_blocks(qapp):
    doc = QTextDocument("primeira\nsegunda")
    marker = HighlightMarker()
    marker.attach(doc)
    # global offsets: "primeira"=0..8, block 2 starts at 9
    marker.ranges = [[6, 12]]
    assert _underlined_spans(doc) == [(0, 6, 2), (1, 0, 3)]


def test_clearing_ranges_removes_underlines(qapp):
    doc = QTextDocument("texto")
    marker = HighlightMarker()
    marker.attach(doc)
    marker.ranges = [[0, 5]]
    marker.ranges = []
    assert _underlined_spans(doc) == []
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `uv run pytest tests/test_highlight_marker.py -v`
Expected: ERROR `ModuleNotFoundError: No module named 'diario.highlight_marker'`

- [ ] **Step 4: Write `src/diario/highlight_marker.py`**

```python
"""Wavy sepia underline rendering for highlighted passages."""
from __future__ import annotations

from PySide6.QtCore import Property, QObject, Signal
from PySide6.QtGui import (QColor, QSyntaxHighlighter, QTextCharFormat,
                           QTextDocument)
from PySide6.QtQuick import QQuickTextDocument

INK_COLOR = "#3a2418"


class _WavyUnderliner(QSyntaxHighlighter):
    def __init__(self, document: QTextDocument, marker: "HighlightMarker"):
        super().__init__(document)
        self._marker = marker

    def highlightBlock(self, text: str) -> None:
        block_start = self.currentBlock().position()
        block_end = block_start + len(text)
        fmt = QTextCharFormat()
        fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)
        fmt.setUnderlineColor(QColor(INK_COLOR))
        for start, end in self._marker._ranges:
            lo = max(start, block_start)
            hi = min(end, block_end)
            if lo < hi:
                self.setFormat(lo - block_start, hi - lo, fmt)


class HighlightMarker(QObject):
    documentChanged = Signal()
    rangesChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._quick_doc: QQuickTextDocument | None = None
        self._underliner: _WavyUnderliner | None = None
        self._ranges: list[tuple[int, int]] = []

    def attach(self, document: QTextDocument) -> None:
        self._underliner = _WavyUnderliner(document, self)

    @Property(QQuickTextDocument, notify=documentChanged)
    def document(self) -> QQuickTextDocument | None:
        return self._quick_doc

    @document.setter
    def document(self, quick_doc: QQuickTextDocument) -> None:
        self._quick_doc = quick_doc
        if quick_doc is not None:
            self.attach(quick_doc.textDocument())
        self.documentChanged.emit()

    @Property("QVariantList", notify=rangesChanged)
    def ranges(self) -> list:
        return [list(r) for r in self._ranges]

    @ranges.setter
    def ranges(self, value: list) -> None:
        self._ranges = [(int(r[0]), int(r[1])) for r in value]
        if self._underliner is not None:
            self._underliner.rehighlight()
        self.rangesChanged.emit()
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_highlight_marker.py -v`
Expected: `3 passed`

- [ ] **Step 6: Register the QML type in `src/diario/main.py`**

Adicionar aos imports:

```python
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterType

from diario.highlight_marker import HighlightMarker
```

E dentro de `main()`, antes de `engine = QQmlApplicationEngine()`:

```python
    qmlRegisterType(HighlightMarker, "Diario", 1, 0, "HighlightMarker")
```

- [ ] **Step 7: Attach in `src/diario/qml/DiaryPage.qml`**

Adicionar ao topo do arquivo:

```qml
import Diario 1.0
```

E dentro do `Item { id: page … }`, após o bloco `Connections`:

```qml
    HighlightMarker {
        document: editor.textDocument
        ranges: store.currentHighlights
    }

    Shortcut {
        sequence: "Ctrl+M"
        onActivated: {
            if (editor.selectionStart < editor.selectionEnd)
                store.toggleHighlight(editor.selectionStart,
                                      editor.selectionEnd)
        }
    }
```

- [ ] **Step 8: Run the whole suite + manual check**

Run: `uv run pytest -v`
Expected: todos passam.

Run: `uv run diario` (desbloqueie)
Expected: selecione um trecho do texto e pressione `Ctrl+M` → sublinhado ondulado sépia sob o trecho. `Ctrl+M` de novo sobre ele → remove. Vá a uma página passada (setup da Task 9), selecione e `Ctrl+M` → destaca também. Feche e reabra: destaques persistem.

- [ ] **Step 9: Commit**

```bash
git add src/diario/highlight_marker.py src/diario/main.py src/diario/qml/DiaryPage.qml tests/conftest.py tests/test_highlight_marker.py
git commit -m "feat: add passage highlighting with wavy sepia underline (Ctrl+M)"
```

---

### Task 11: Packaging (PyInstaller) and README

**Files:**
- Create: `diario.spec`
- Create: `README.md`
- Modify: `pyproject.toml` (adicionar pyinstaller ao grupo dev)

**Interfaces:**
- Consumes: aplicação completa (Tasks 1–10).
- Produces: `dist/diario-antigo/` executável standalone; documentação de uso e build.

- [ ] **Step 1: Add pyinstaller to `pyproject.toml`** — trocar a linha do grupo dev:

```toml
[dependency-groups]
dev = ["pytest>=8", "pyinstaller>=6"]
```

Run: `uv sync --all-groups`

- [ ] **Step 2: Write `diario.spec`**

```python
# PyInstaller spec — build with: uv run pyinstaller diario.spec
a = Analysis(
    ["src/diario/main.py"],
    pathex=["src"],
    binaries=[],
    datas=[
        ("src/diario/assets", "diario/assets"),
        ("src/diario/qml", "diario/qml"),
    ],
    hiddenimports=[],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="diario-antigo",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="diario-antigo")
```

- [ ] **Step 3: Build and smoke-test the bundle**

```bash
uv run pyinstaller diario.spec
QT_QPA_PLATFORM=offscreen timeout 5 ./dist/diario-antigo/diario-antigo; echo "exit=$?"
```

Expected: build termina sem erros; a execução dá `exit=124` (viva até o timeout) sem erros QML no stderr. Depois rode `./dist/diario-antigo/diario-antigo` sem offscreen e confira a tela de senha. (Windows/macOS: o mesmo `uv run pyinstaller diario.spec` na plataforma alvo produz o bundle nativo — PyInstaller não faz cross-build.)

- [ ] **Step 4: Write `README.md`**

```markdown
# Diário Antigo

Diário pessoal de desktop com visual de pergaminho antigo, inspirado nos
diários de Marco Aurélio e Santo Agostinho. Uma página por dia, escrita em
Tangerine sobre papel envelhecido, tudo criptografado com AES-256-GCM.

## Uso

- Na primeira execução, crie a senha do diário. **Não há recuperação:**
  se esquecer a senha, o diário está perdido para sempre.
- O app sempre abre na página de hoje — a única editável.
- **Navegação:** clique nas bordas esquerda/direita da janela, ou use as
  setas ← → (na página de hoje, pressione `Esc` antes, para soltar o cursor
  do texto).
- **Destaques:** selecione um trecho e pressione `Ctrl+M` para aplicar ou
  remover um sublinhado ondulado. Funciona também em páginas passadas.
- O texto é salvo automaticamente (sempre criptografado) enquanto você
  escreve e ao fechar. O arquivo fica em
  `~/.local/share/DiarioAntigo/diary.enc` (Linux), com uma cópia de
  segurança `.bak` da gravação anterior.

## Desenvolvimento

```bash
uv sync --all-groups   # instala dependências
uv run diario          # roda o app
uv run pytest          # roda os testes
```

## Empacotamento

```bash
uv run pyinstaller diario.spec   # gera dist/diario-antigo/
```

Rode o comando na plataforma alvo (Linux, Windows ou macOS) — PyInstaller
não faz cross-build.

## Licenças de assets

Veja `src/diario/assets/ART_SOURCES.md` (fonte Tangerine sob SIL OFL 1.1;
gravuras ukiyo-e em domínio público).
```

- [ ] **Step 5: Final full-suite run**

Run: `uv run pytest -v`
Expected: todos passam.

- [ ] **Step 6: Commit**

```bash
git add diario.spec README.md pyproject.toml
git commit -m "chore: add PyInstaller packaging and README"
```

