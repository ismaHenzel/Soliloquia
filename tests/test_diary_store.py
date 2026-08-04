import pytest

from diario import crypto
from diario.diary_store import DiaryStore
from diario.page import today_iso

# TODO(temporary): still hardcoded to "pt" until Task 9 threads the chosen
# language through here.
from diario.strings import format_date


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
    s = DiaryStore(data_file=tmp_path / "diary.enc", today="2026-07-20")
    s.createPassword("s")
    assert s.currentDate == "2026-07-20"


def test_the_store_hands_over_an_iso_date(tmp_path, qapp):
    """Writing it out is the screen's business: the store knows no language."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")

    assert store.currentDate == today_iso()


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
    assert found[0]["label"] == "A VIAGEM"
    assert found[0]["start"] == 25


def test_list_chapters_carries_the_date_written_out(store):
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    store.createChapter(5, 13)

    listed = store.listChapters("")

    assert listed[0]["title"] == "A VIAGEM"
    assert listed[0]["dateLabel"] == format_date(store.writtenDates[0], "pt")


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
