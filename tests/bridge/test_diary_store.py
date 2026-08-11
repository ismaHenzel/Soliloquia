import threading
import time
from pathlib import Path

import pytest

from diario.bridge import diary_store
from diario.bridge.diary_store import DiaryStore, backup_of
from diario.core import crypto


@pytest.fixture
def store(tmp_path, qapp):
    return DiaryStore(data_file=tmp_path / "diary.enc")


def _wait_for(path: Path, timeout: float = 5.0) -> bool:
    """Whether `path` shows up within `timeout`.

    `saveNow` writes on the worker thread, so a file it produces is not on
    disk the moment the call returns.
    """

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if path.exists():
            return True
        time.sleep(0.01)

    return False


def _refuse_to_unlink(name: str):
    """A `Path.unlink` that raises on files called `name*` and on nothing else.

    Everything else has to keep working: `_atomic_write` unlinks its own
    temporary file, and breaking that would fail a save rather than the delete
    under test.
    """
    real_unlink = Path.unlink

    def unlink(self: Path, missing_ok: bool = False) -> None:
        if self.name.startswith(name):
            raise PermissionError(f"[Errno 13] Permission denied: '{self}'")
        real_unlink(self, missing_ok=missing_ok)

    return unlink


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
    store.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))
    assert store.createPassword("") is False
    assert errors == [("emptyPassword", "")]
    assert store.state == "first_run"


def test_unlock_roundtrip(tmp_path, qapp):
    first = DiaryStore(data_file=tmp_path / "diary.enc")
    first.createPassword("segredo")
    first.setCurrentText("hoje escrevi")
    first.finalize()

    second = DiaryStore(data_file=tmp_path / "diary.enc")
    assert second.state == "locked"
    assert second.unlock("segredo") is True
    assert second.state == "unlocked"
    assert second.currentText == "hoje escrevi"


def test_unlock_wrong_password_emits_error(tmp_path, qapp):
    DiaryStore(data_file=tmp_path / "diary.enc").createPassword("certa")
    second = DiaryStore(data_file=tmp_path / "diary.enc")
    errors = []
    second.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))
    assert second.unlock("errada") is False
    assert errors == [("wrongPassword", "")]
    assert second.state == "locked"


def test_lock_saves_the_pending_text_before_wiping_it(tmp_path, qapp):
    """The autosave is still armed when the scroll closes; nothing may be lost."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.setCurrentText("escrito e trancado")

    store.lock()

    reopened = DiaryStore(data_file=tmp_path / "diary.enc")
    assert reopened.unlock("segredo") is True
    assert reopened.currentText == "escrito e trancado"


def test_lock_leaves_no_plaintext_behind(tmp_path, qapp):
    """The point of locking: the pages and the key are gone from memory."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.setCurrentText("escrito e trancado")

    store.lock()

    assert store.state == "locked"
    assert store.pageCount == 0
    assert store.currentText == ""
    assert store.currentDate == ""


def test_lock_then_unlock_brings_the_diary_back(tmp_path, qapp):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.setCurrentText("escrito e trancado")
    store.lock()

    assert store.unlock("segredo") is True
    assert store.currentText == "escrito e trancado"


def test_lock_on_an_already_locked_diary_does_nothing(tmp_path, qapp):
    DiaryStore(data_file=tmp_path / "diary.enc").createPassword("segredo")
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    before = (tmp_path / "diary.enc").read_bytes()

    store.lock()

    assert store.state == "locked"
    assert (tmp_path / "diary.enc").read_bytes() == before


def test_writing_after_lock_cannot_reach_the_file(tmp_path, qapp):
    """No key in memory, so a stray editor echo must not overwrite the diary."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.setCurrentText("o texto verdadeiro")
    store.lock()
    sealed = (tmp_path / "diary.enc").read_bytes()

    store.setCurrentText("eco do editor")
    store.saveNow()

    assert (tmp_path / "diary.enc").read_bytes() == sealed


def test_corrupted_file_refuses_overwrite(tmp_path, qapp):
    path = tmp_path / "diary.enc"
    path.write_bytes(b"NOPE" + b"\x00" * 100)
    s = DiaryStore(data_file=path)
    errors = []
    s.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))
    assert s.unlock("qualquer") is False
    assert errors == [("corrupted", "")]
    before = path.read_bytes()
    s.saveNow()
    s._executor.shutdown(wait=True)
    assert path.read_bytes() == before


def test_backup_rotation(tmp_path, qapp):
    s = DiaryStore(data_file=tmp_path / "diary.enc")
    s.createPassword("segredo")
    v1 = (tmp_path / "diary.enc").read_bytes()
    s.setCurrentText("mais texto")
    s.finalize()
    assert (tmp_path / "diary.enc.bak").read_bytes() == v1


def test_current_date_is_the_stored_iso_date(tmp_path, qapp):
    """Writing it out is the screen's business: the store knows no language."""
    s = DiaryStore(data_file=tmp_path / "diary.enc", today="2026-07-20")
    s.createPassword("s")
    assert s.currentDate == "2026-07-20"


def _two_day_diary(tmp_path):
    """Builds a diary with one past page ("2026-07-18") and reopens it "today"."""
    path = tmp_path / "diary.enc"
    s1 = DiaryStore(data_file=path, today="2026-07-18")
    s1.createPassword("s")
    s1.setCurrentText("página do passado")
    s1.finalize()

    s2 = DiaryStore(data_file=path, today="2026-07-20")
    assert s2.unlock("s") is True
    return s2


def test_today_page_is_appended_on_unlock(tmp_path, qapp):
    s = _two_day_diary(tmp_path)
    assert s.pageCount == 2
    assert s.currentIsToday is True
    assert s.currentText == ""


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


def test_navigation_stops_at_bounds(tmp_path, qapp):
    s = _two_day_diary(tmp_path)
    assert s.currentIndex == 1
    s.goNext()
    assert s.currentIndex == 1
    s.goPrevious()
    assert s.currentIndex == 0
    s.goPrevious()
    assert s.currentIndex == 0


def test_toggle_highlight_add_then_remove(store):
    store.createPassword("s")
    store.setCurrentText("uma frase memorável")
    store.toggleHighlight(4, 10)
    assert store.currentHighlights == [[4, 10]]
    store.toggleHighlight(6, 8)  # overlaps the existing one -> removes it
    assert store.currentHighlights == []


def test_toggle_highlight_ignores_empty_selection(store):
    store.createPassword("s")
    store.toggleHighlight(5, 5)
    store.toggleHighlight(7, 3)
    assert store.currentHighlights == []


def test_highlights_allowed_on_past_pages(tmp_path, qapp):
    s = _two_day_diary(tmp_path)
    s.goPrevious()
    s.toggleHighlight(0, 6)
    assert s.currentHighlights == [[0, 6]]


def test_set_today_text_arms_autosave_debounce(store):
    store.createPassword("s")
    assert store._autosave.isActive() is False
    store.setCurrentText("olá")
    assert store._autosave.isActive() is True
    assert store._autosave.interval() == 2000


def test_finalize_persists_everything(tmp_path, qapp):
    s = DiaryStore(data_file=tmp_path / "diary.enc")
    s.createPassword("s")
    s.setCurrentText("texto final")
    s.toggleHighlight(0, 5)
    s.finalize()
    s2 = DiaryStore(data_file=tmp_path / "diary.enc")
    assert s2.unlock("s") is True
    assert s2.currentText == "texto final"
    assert s2.currentHighlights == [[0, 5]]


def test_saving_after_finalize_is_a_no_op(store):
    """The executor is shut down by then; submitting to it used to raise."""
    store.createPassword("s")
    store.finalize()

    store.setCurrentText("escrito depois do fim")
    store.saveNow()  # must not raise "cannot schedule new futures after shutdown"


def test_a_damaged_payload_is_reported_not_raised(tmp_path, qapp):
    """Right password, unreadable contents: the file is corrupt, not the key."""
    path = tmp_path / "diary.enc"
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    path.write_bytes(crypto.encrypt(key, salt, b"{}"))  # decrypts, but has no pages

    s = DiaryStore(data_file=path)
    errors = []
    s.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))

    assert s.unlock("s") is False
    assert errors == [("corrupted", "")]


def test_a_damaged_payload_refuses_to_overwrite_the_file(tmp_path, qapp):
    path = tmp_path / "diary.enc"
    salt = crypto.generate_salt()
    key = crypto.derive_key("s", salt)
    path.write_bytes(crypto.encrypt(key, salt, b"nao sou json"))
    before = path.read_bytes()

    s = DiaryStore(data_file=path)
    s.unlock("s")
    s.finalize()

    assert path.read_bytes() == before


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


def test_removing_a_chapter_leaves_the_writing_alone(store):
    """The way back from a chapter made by mistake."""
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    store.removeChapter(5, 13)

    assert store.currentChapterTitles == []
    assert store.currentText == "Hoje A VIAGEM comecou"


def test_removing_takes_only_the_chapter_the_selection_titles(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou. E OUTRO veio depois.")
    store.createChapter(5, 13)
    store.createChapter(25, 30)

    store.removeChapter(26, 28)  # part of the second title is enough

    assert store.currentChapterTitles == [[5, 13]]


def test_removing_outside_every_title_changes_nothing(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    store.removeChapter(15, 20)

    assert store.currentChapterTitles == [[5, 13]]


def test_removing_a_chapter_survives_a_save_and_reopen(tmp_path, qapp):
    """The undo has to reach the disk, or it comes back on the next unlock."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path, today="2026-07-20")
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)
    store.removeChapter(5, 13)
    store.finalize()

    reopened = DiaryStore(data_file=path, today="2026-07-20")
    reopened.unlock("segredo")

    assert reopened.currentChapterTitles == []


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


def test_go_to_date_jumps_straight_to_a_page(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    assert store.goToDate("2026-07-18") is True
    assert store.currentDate == "2026-07-18"


def test_go_to_a_date_with_no_page_fails_and_stays_put(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    assert store.goToDate("2026-01-01") is False
    assert store.currentDate == "2026-07-20"


def test_written_dates_lists_the_pages(tmp_path, qapp):
    store = _two_day_diary(tmp_path)

    assert store.writtenDates == ["2026-07-18", "2026-07-20"]


def test_find_text_returns_records_qml_can_read(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou no mar.")
    store.createChapter(5, 13)

    found = store.findText("mar")

    assert len(found) == 1
    assert found[0]["title"] == "A VIAGEM"
    assert found[0]["start"] == 25


def test_list_chapters_carries_the_date_unwritten(store):
    """The screen writes the date out, in the language in force there."""
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    listed = store.listChapters("")

    assert listed[0]["title"] == "A VIAGEM"
    assert listed[0]["date"] == store.writtenDates[0]
    assert "dateLabel" not in listed[0]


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


def test_the_store_reports_a_key_and_not_a_sentence(tmp_path, qapp):
    """The store knows no language: what it reports is what went wrong, and
    turning that into a sentence is the screen's business."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    errors = []
    store.errorOccurred.connect(lambda key, detail: errors.append((key, detail)))

    store.createPassword("")

    assert errors == [("emptyPassword", "")]


# ------------------------------------------------- changing the password


def test_the_right_password_is_recognised(tmp_path, qapp):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")

    assert store.verifyPassword("segredo") is True
    assert store.verifyPassword("outra") is False
    assert store.verifyPassword("") is False


def test_a_locked_diary_recognises_nothing(tmp_path, qapp):
    """There is no key in memory to compare against, and no file is read."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")

    assert store.verifyPassword("segredo") is False


def test_the_new_password_opens_the_diary_and_the_old_one_does_not(tmp_path, qapp):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    assert store.changePassword("outra") is True
    store.finalize()

    reopened = DiaryStore(data_file=path)
    assert reopened.unlock("outra") is True
    assert reopened.currentText == "meu texto secreto"

    stale = DiaryStore(data_file=path)
    assert stale.unlock("segredo") is False


def test_the_old_password_is_left_no_copy_to_open(tmp_path, qapp):
    """The .bak is a whole diary under the password just abandoned."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("primeiro")
    store.saveNow()
    store.setCurrentText("segundo")

    store.changePassword("outra")

    assert not backup_of(path).exists()

    # The autosave is still armed and the worker still holds this store. Left
    # that way, the last reference is dropped on the worker thread, the timer
    # is killed from the wrong thread and a later test's event loop walks into
    # freed memory. `finalize` puts both down here, on this thread.
    store.finalize()


def test_a_copy_that_will_not_go_is_said_out_loud(tmp_path, qapp, monkeypatch):
    """That `unlink` was the one call in the function left unwrapped.

    It runs after the new password is already on disk, so an exception there
    threw out of a `@Slot`: QML read the exception as a falsy answer with
    nothing said, and the `.bak` -- a whole diary under the password just
    abandoned, the very thing the call exists to remove -- was left in the
    folder with nobody told. `False` still, because "done" is the one answer
    that would be wrong here, but with a reason attached to it now.
    """
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    store.saveNow()
    assert _wait_for(backup_of(path)), "there was no copy for the change to remove"

    reported = []
    store.errorOccurred.connect(lambda key, detail: reported.append((key, detail)))

    monkeypatch.setattr(Path, "unlink", _refuse_to_unlink("diary.enc"))

    assert store.changePassword("outra") is False

    assert [key for key, _ in reported] == ["oldCopyNotRemoved"]
    assert reported[0][1] != "", "the reader was told nothing about why"
    assert store.verifyPassword("outra") is True, "the change did not land after all"

    store.finalize()


def test_an_empty_new_password_is_refused(tmp_path, qapp):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")

    assert store.changePassword("") is False
    assert store.verifyPassword("segredo") is True, "the old key was thrown away"


# ------------------------------------------------------ destroying it all


def test_destroying_takes_both_files(tmp_path, qapp):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("primeiro")
    store.saveNow()
    store.setCurrentText("segundo")
    store.saveNow()

    # Without this the assertion below proves nothing: break `_rotate_backup`
    # so no .bak is ever taken and "the .bak is gone" stays green while the
    # destruction never had a second file to take.
    assert _wait_for(backup_of(path)), "there was no backup for the destruction to take"

    assert store.destroy() is True

    assert not path.exists()
    assert not backup_of(path).exists(), "the diary is still on disk, encrypted"


def test_destroying_starts_the_diary_over(tmp_path, qapp):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    store.destroy()

    assert store.state == "first_run"
    assert store.pageCount == 0
    assert store.currentText == ""


def test_a_destruction_that_cannot_delete_leaves_the_diary_openable(
    tmp_path, qapp, monkeypatch
):
    """A read-only folder, or a Windows handle on `diary.enc`, and the unlink
    raises.

    The early return used to leave the state at `first_run` with the pages,
    the key and the plaintext still in memory. The screen was then shown "your
    diary is gone, create a password" over a `diary.enc` that was still there
    and still opened with the old password -- and `verifyPassword` answered
    `False` on the state check, so there was no way to try the destruction
    again either. Doing what that screen asked rotated the real diary into the
    `.bak` and then overwrote that too.
    """
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    reported = []
    store.errorOccurred.connect(lambda key, detail: reported.append((key, detail)))

    monkeypatch.setattr(Path, "unlink", _refuse_to_unlink("diary.enc"))

    assert store.destroy() is False

    assert [key for key, _ in reported] == ["destroyFailed"]
    assert reported[0][1] != "", "the reader was told nothing about why"
    assert path.exists(), "the diary went after the destruction said it had not"
    assert store.state == "unlocked", "the session sits in first_run holding a diary"
    assert store.verifyPassword("segredo") is True, "there is no way to try again"
    assert store.currentText == "meu texto secreto"

    store.finalize()


def test_a_write_in_flight_does_not_bring_the_diary_back(tmp_path, qapp, monkeypatch):
    """The one ordering that matters.

    A save already on the worker finishes after the files are unlinked and
    writes the diary straight back, which is a destruction that undoes itself
    a moment later. Draining before deleting is what stops it.

    The disk write is slowed on purpose. At full speed the worker wins the
    race on its own nearly every time, and the test stays green with the drain
    deleted -- a race decided by luck holds nothing. Slowing it makes the
    window real: `in_flight` proves the save is on the worker before the
    destruction starts, and `landed` proves it finished before we look.
    """
    path = tmp_path / "diary.enc"
    in_flight = threading.Event()
    landed = threading.Event()
    real_write = diary_store._atomic_write

    def slow_write(target: Path, blob: bytes) -> None:
        in_flight.set()
        time.sleep(0.3)
        real_write(target, blob)
        landed.set()

    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    monkeypatch.setattr(diary_store, "_atomic_write", slow_write)
    store.saveNow()
    assert in_flight.wait(5), "the save never reached the worker"

    store.destroy()

    assert landed.wait(5), "the save never finished"
    assert not path.exists()
    assert not backup_of(path).exists()


def test_a_diary_created_after_a_destruction_still_reaches_the_disk(tmp_path, qapp):
    """`shutdown` closes the executor for good; without a new one the save is
    a no-op and the loss is silent.

    The `saveNow` is the whole test: it is what the autosave timer calls, and
    it is the only path that goes through the worker. Without it the writing
    reaches the disk by `finalize`'s synchronous save whether the worker is
    alive or dead, and a closed executor goes unnoticed.
    """
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.destroy()

    assert store.createPassword("nova") is True
    store.setCurrentText("começando de novo")
    store.saveNow()
    store.finalize()

    reopened = DiaryStore(data_file=path)
    assert reopened.unlock("nova") is True
    assert reopened.currentText == "começando de novo"


def test_a_write_in_flight_cannot_reseal_the_diary_with_the_old_key(
    tmp_path, qapp, monkeypatch
):
    """A save carries the key it was submitted with, not the current one.

    `saveNow` binds `_sealed` as an argument, so a write still running while
    the password changes is a whole diary under the key being abandoned.
    Landing last it overwrites the freshly re-sealed file -- and the `.bak`
    that could have opened it has just been deleted, so the new password
    stops opening the diary at all. Draining before re-sealing is what stops
    it.

    Only the worker's write is slowed, so that it is the one that lands last;
    slowing both would let the main thread's write finish second and the test
    would pass with the drain deleted.
    """
    path = tmp_path / "diary.enc"
    in_flight = threading.Event()
    landed = threading.Event()
    main = threading.current_thread()
    real_write = diary_store._atomic_write

    def slow_write(target: Path, blob: bytes) -> None:
        if threading.current_thread() is main:
            real_write(target, blob)
            return
        in_flight.set()
        time.sleep(0.3)
        real_write(target, blob)
        landed.set()

    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    monkeypatch.setattr(diary_store, "_atomic_write", slow_write)
    store.saveNow()
    assert in_flight.wait(5), "the save never reached the worker"

    assert store.changePassword("outra") is True

    assert landed.wait(5), "the save never finished"

    reopened = DiaryStore(data_file=path)
    assert reopened.unlock("outra") is True
    assert reopened.currentText == "meu texto secreto"

    store.finalize()


def test_a_change_that_cannot_be_written_keeps_the_old_password_working(
    tmp_path, qapp, monkeypatch
):
    """A full disk must not cost the reader both passwords at once.

    The write is what makes the new password real. Answering True after it
    failed -- and deleting the `.bak` on the way out -- would leave the file
    sealed under the abandoned password, the store claiming the new one, and
    no readable copy left anywhere.
    """
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")

    def full_disk(target: Path, blob: bytes) -> None:
        raise OSError("no space left on device")

    failures = []
    store.saveFailed.connect(lambda key, detail: failures.append(key))
    monkeypatch.setattr(diary_store, "_atomic_write", full_disk)

    assert store.changePassword("outra") is False

    assert failures == ["saveFailed"]
    assert backup_of(path).exists(), "the last readable copy was deleted"
    assert store.verifyPassword("segredo") is True
    assert store.verifyPassword("outra") is False

    # No `monkeypatch.undo()` here: the autouse `fast_scrypt` holds the same
    # MonkeyPatch instance, so undoing would also put SCRYPT_N back to its
    # production value and the unlock below would derive a different key.
    # Nothing under this line writes, so the raising `_atomic_write` can stay.
    stale = DiaryStore(data_file=path)
    assert stale.unlock("segredo") is True, "the file no longer opens at all"

    store.finalize()


def test_a_locked_diary_destroys_nothing(tmp_path, qapp):
    """Destroying is irreversible, so it costs more than one mis-wired signal.

    The password gate lives in QML, where a wrong `onTriggered` is one line.
    The store refuses on its own too, the way `verifyPassword` and
    `changePassword` already do.
    """
    path = tmp_path / "diary.enc"
    first = DiaryStore(data_file=path)
    first.createPassword("segredo")
    first.finalize()

    locked = DiaryStore(data_file=path)
    assert locked.state == "locked"

    assert locked.destroy() is False
    assert path.exists(), "a locked diary was erased"
