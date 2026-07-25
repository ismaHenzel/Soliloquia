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
