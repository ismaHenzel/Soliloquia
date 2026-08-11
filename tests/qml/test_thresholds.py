"""The two screens reached from the foot of the appearance panel.

They are modes of an unlocked session rather than states of the store, so the
window has to be asked which threshold is open -- `DiaryStore.state` says
"unlocked" the whole time either of them is on screen.
"""

from pathlib import Path

import pytest
from helpers.qmltree import click as _click
from helpers.qmltree import find as _find
from helpers.qmltree import find_all as _find_all
from helpers.qmltree import has_property as _has_property
from helpers.qmltree import key_press as _key_press
from helpers.qmltree import spin as _spin
from helpers.qmltree import until as _until
from PySide6.QtCore import Q_ARG, QMetaObject, Qt

from diario.bridge import diary_store
from diario.bridge.diary_store import DiaryStore
from diario.core.strings import TEXTS


def _wording(key):
    """The word for `key` in each of the three languages.

    Which one the panel is lettered in depends on the machine's locale, so a
    test that named the Portuguese would pass or fail by where it ran.
    """
    return {table[key] for table in TEXTS.values()}


def _diary_page(root):
    """The diary page, waited for rather than assumed.

    The window swaps it in when the store unlocks, and how long that takes is
    the machine's business: reading the tree a fixed moment later found no page
    at all once, on a loaded runner, and failed a test that had nothing to do
    with what it was reporting.
    """
    assert _until(lambda: _find(root, _has_property("fontSize")) is not None), (
        "the diary page never arrived"
    )

    return _find(root, _has_property("fontSize"))


def _settings(root):
    assert _until(lambda: _find(root, _has_property("swatchesShown")) is not None), (
        "the appearance panel was never created"
    )

    return _find(root, _has_property("swatchesShown"))


def _open_settings(root):
    panel = _settings(root)
    QMetaObject.invokeMethod(panel, "toggle")
    assert _until(lambda: panel.property("open") is True)
    _spin()
    return panel


def test_the_panel_offers_both_at_its_foot(tmp_path, ui):
    """Named by key rather than by sentence: the app starts in English unless
    the machine says otherwise, so asserting on Portuguese would pass or fail
    by locale."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    panel = _open_settings(root)
    labels = {
        child.property("label") for child in _find_all(panel, _has_property("label"))
    }

    for key in ("changePassword", "destroyDiary"):
        assert labels & _wording(key), f"no word in the panel says {key}"


@pytest.mark.parametrize(
    ("key", "threshold"),
    [("destroyDiary", "destroy"), ("changePassword", "changePassword")],
    ids=["destroy", "change the password"],
)
def test_the_word_at_the_foot_of_the_panel_opens_its_screen(
    tmp_path, ui, key, threshold
):
    """The whole path, clicked: the panel raises a signal it never answers, the
    page passes it on, and the window is what opens a screen.

    Nothing else here walks it. Raising the page's signal by hand -- which the
    tests below do, because that is the seam they are about -- skips the word,
    the panel and the relay, and would leave a word wired to nothing looking
    exactly like a word that works.

    The window is given a size first, and that is not decoration: offscreen it
    is opened maximised at whatever the runner offers, which here has been both
    1042 and 517 points tall. The rows want 597, so on the short one the two
    words at the foot are rolled past the end of the sheet and a click aimed at
    them lands outside the window entirely. Sizing the window is what makes the
    aim mean anything.
    """
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    root.setProperty("width", 1000)
    root.setProperty("height", 800)
    assert _until(lambda: root.property("height") == 800)

    panel = _open_settings(root)
    words = [
        child
        for child in _find_all(panel, _has_property("label"))
        if child.property("label") in _wording(key)
    ]
    assert len(words) == 1, f"expected one word for {key}, found {len(words)}"

    _click(root, words[0])

    assert _until(lambda: root.property("threshold") == threshold), (
        f"the word for {key} left the window on {root.property('threshold')!r}"
    )


def test_asking_to_destroy_opens_the_destroy_screen(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    page = _diary_page(root)
    QMetaObject.invokeMethod(page, "destroyRequested")
    _spin()

    assert root.property("threshold") == "destroy"
    assert store.state == "unlocked", "the store has no business changing yet"


def test_asking_to_change_the_password_opens_that_screen(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    page = _diary_page(root)
    QMetaObject.invokeMethod(page, "passwordChangeRequested")
    _spin()

    assert root.property("threshold") == "changePassword"


def test_cancelling_a_threshold_gives_the_diary_back(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    _spin()

    page = _diary_page(root)
    QMetaObject.invokeMethod(page, "destroyRequested")
    _spin()

    # Without this the test would pass on a window that never swapped anything:
    # a page that never left is a page that trivially "came back".
    assert _find(root, _has_property("fontSize")) is None, (
        "the diary is still there behind the threshold"
    )

    root.setProperty("threshold", "")
    _spin()

    assert _until(lambda: _find(root, _has_property("fontSize")) is not None), (
        "the page never came back"
    )
    assert store.currentText == "meu texto secreto", "the text did not survive"


def _destroy_screen(root):
    return _find(root, _has_property("asking"))


def _open_destroy(root):
    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "destroyRequested")
    _spin()
    screen = _destroy_screen(root)
    assert screen is not None, "the destroy screen never loaded"
    return screen


def _click_word(root, key):
    """Clicks the one action in the tree whose rendered label is `key`.

    By label rather than by position in the row: the destroy screen swaps
    which slot is destructive between its two steps, so a fixed offset would
    aim at the wrong word depending on when it ran.
    """
    words = [
        child
        for child in _find_all(root, _has_property("label"))
        if child.property("label") in _wording(key)
    ]
    assert len(words) == 1, f"expected one word for {key}, found {len(words)}"
    _click(root, words[0])


def test_the_wrong_password_does_not_get_past_the_first_step(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "errada")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()

    assert screen.property("asking") is True, "a wrong password reached the question"
    assert store.state == "unlocked"


def test_the_right_password_reaches_the_question_but_destroys_nothing(tmp_path, ui):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()

    assert screen.property("asking") is False, "the question never came"
    assert path.exists(), "the diary went before anybody said yes"


def test_confirming_destroys_the_diary_and_asks_for_a_new_password(tmp_path, ui):
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    QMetaObject.invokeMethod(screen, "confirm")
    _spin(600)

    assert not path.exists()
    assert store.state == "first_run"
    assert root.property("threshold") == "", "the threshold stayed up"
    assert _find(root, _has_property("registering")) is not None, (
        "the screen that asks for a new password never came"
    )


def test_clicking_the_advance_word_checks_the_password_first(tmp_path, ui):
    """`submit`/`confirm` above are called by `QMetaObject.invokeMethod`, which
    proves the functions themselves are right but nothing about which word in
    the row calls which one. Inverting the row's wiring would still pass every
    test above while making a click on the first word destroy the diary with
    no password checked and no question asked -- only a real click on the
    rendered word closes that gap."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    _click_word(root, "keepGoing")
    _spin()

    assert screen.property("asking") is False, "the click did not advance the step"
    assert path.exists(), "the diary went before anybody said yes"


def test_clicking_the_destructive_word_destroys_the_diary(tmp_path, ui):
    """The other half of the same seam: the word that actually erases the
    diary has to be the one bound to `confirm`, and only a click aimed at its
    rendered label proves that -- the destructive word moves to the other
    slot on this step, see `DestroyScroll.qml`."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("asking") is False

    _click_word(root, "destroyConfirm")
    _spin(600)

    assert not path.exists()


def test_confirming_before_the_question_does_nothing(tmp_path, ui):
    """`confirm` is a public function and `asking` a plain writable property,
    so a mis-wired signal is one line away from calling `confirm` straight
    from step one. The guard inside it is the only thing standing between
    that and an unconditional erase -- calling it before the question was
    ever asked has to be a no-op."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "confirm")
    _spin(600)

    assert screen.property("asking") is True, "confirm advanced the step by itself"
    assert path.exists(), "confirm erased the diary before the question was asked"
    assert store.state == "unlocked"


def _refuse_to_unlink():
    """A `Path.unlink` that raises on the diary and on nothing else.

    Anything else has to keep working: `_atomic_write` unlinks its own
    temporary file, and breaking that would fail a later save rather than the
    destruction under test.
    """
    real_unlink = Path.unlink

    def unlink(self, missing_ok=False):
        if self.name.startswith("diary.enc"):
            raise PermissionError(f"[Errno 13] Permission denied: '{self}'")
        real_unlink(self, missing_ok=missing_ok)

    return unlink


def _shown_words(root, key):
    """The rendered lines that open with the wording of `key`, in any language.

    Opens with rather than equals: the error line carries the operating
    system's own message after the sentence, and that half is the actionable
    one.
    """
    words = _wording(key)

    return [
        child
        for child in _find_all(root, _has_property("text"))
        if isinstance(child.property("text"), str)
        and any(child.property("text").startswith(word) for word in words)
    ]


def test_a_destruction_that_fails_stays_on_the_screen_and_says_so(
    tmp_path, ui, monkeypatch
):
    """`confirm` used to throw `destroy()`'s answer away and dismiss the screen
    whatever it said, and the screen listened to the store for nothing at all.

    A refused unlink -- a read-only data folder, a Windows handle on the file
    -- therefore closed the threshold onto "create your diary's password" over
    a `diary.enc` that was still there and still opened with the old one. The
    reader, believing the diary gone, then did what the screen asked, and
    `createPassword` rotated the real diary into the `.bak` before the next
    autosave overwrote that too: the destruction happened, unannounced,
    minutes past the point where it could have been retried.
    """
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    _spin()

    monkeypatch.setattr(Path, "unlink", _refuse_to_unlink())

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("asking") is False

    QMetaObject.invokeMethod(screen, "confirm")
    _spin(600)

    assert screen.property("errorKey") == "destroyFailed"
    assert screen.property("errorDetail") != "", "the reader was told nothing about why"
    assert root.property("threshold") == "destroy", "the threshold closed anyway"
    assert path.exists(), "the diary went after the screen said it had not"

    said = _shown_words(root, "destroyFailed")
    assert len(said) == 1, f"expected the line once on the screen, found {len(said)}"
    assert said[0].property("visible") is True, "the line is there, and invisible"

    assert store.state == "unlocked", "the session sits in first_run holding a diary"
    assert store.verifyPassword("segredo") is True, "there is no way to try again"


def test_going_back_after_a_failed_destruction_clears_the_stale_error(
    tmp_path, ui, monkeypatch
):
    """`back()` on this screen never cleared the error, the way the change
    screen's does.

    "The diary could not be erased" is raised on the question step and has
    nothing to say about the password field it would otherwise be left sitting
    under, one step back -- where it reads as if the password had been refused.
    """
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    monkeypatch.setattr(Path, "unlink", _refuse_to_unlink())

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    QMetaObject.invokeMethod(screen, "confirm")
    _spin(600)
    assert screen.property("errorKey") == "destroyFailed"

    QMetaObject.invokeMethod(screen, "back")
    _spin()

    assert screen.property("asking") is True
    assert screen.property("errorKey") == "", "the stale error followed the step back"
    assert screen.property("errorDetail") == ""


def test_escape_backs_out_of_the_destroy_screen(tmp_path, ui):
    """Escape closes every other panel in this app; a screen that swallowed it
    would be the first thing here with no way out but the mouse. A real key
    event is what proves the `Shortcut` itself is wired -- calling `back()` by
    hand exercises the function but says nothing about whether Escape reaches
    it."""
    path = tmp_path / "diary.enc"
    store = DiaryStore(data_file=path)
    root = ui.load(store)
    store.createPassword("segredo")
    store.saveNow()
    _spin()

    screen = _open_destroy(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("asking") is False

    _key_press(root, Qt.Key_Escape)
    _spin()
    assert screen.property("asking") is True, "escape did not step back"

    _key_press(root, Qt.Key_Escape)
    _spin()
    assert root.property("threshold") == "", "escape did not leave"
    assert path.exists(), "backing out destroyed the diary"


def _change_screen(root):
    return _find(root, _has_property("confirming"))


def _open_change(root):
    page = _find(root, _has_property("fontSize"))
    QMetaObject.invokeMethod(page, "passwordChangeRequested")
    _spin()
    screen = _change_screen(root)
    assert screen is not None, "the change-password screen never loaded"
    return screen


def test_the_wrong_current_password_does_not_reach_the_new_one(tmp_path, ui):
    """`confirming is False` alone is also what a `submit()` that did nothing
    at all would leave behind -- it starts out `False`. The refusal has to be
    said, and the wrong password taken off the field, for the step to have been
    reached and turned back rather than never entered."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "errada")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()

    assert screen.property("confirming") is False
    assert screen.property("errorKey") == "wrongPassword"
    assert screen.property("typed") == "", "the refused password was left on the field"


def test_new_passwords_that_disagree_are_refused(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("confirming") is True

    screen.setProperty("fresh", "uma")
    screen.setProperty("again", "outra")
    QMetaObject.invokeMethod(screen, "commit")
    _spin()

    assert store.verifyPassword("segredo") is True, "the password changed anyway"


def test_an_empty_new_password_says_so_and_stays_on_the_screen(tmp_path, ui):
    """`changePassword` returns `false` for two reachable reasons -- a blank
    new password and a write that never landed -- and the screen used to
    answer both with "emptyPassword" regardless of which one happened. This
    is the branch where the new password really is blank, so that key is
    finally the right one, and this is what proves it is read from the store
    rather than guessed."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    screen.setProperty("fresh", "")
    screen.setProperty("again", "")
    QMetaObject.invokeMethod(screen, "commit")
    _spin()

    assert screen.property("errorKey") == "emptyPassword"
    assert root.property("threshold") == "changePassword", "the screen left anyway"
    assert store.verifyPassword("segredo") is True, "the password changed anyway"


def test_a_write_that_fails_says_so_and_does_not_blame_the_password(
    tmp_path, ui, monkeypatch
):
    """The other reachable reason `changePassword` can return `false`: the
    write itself failed, on a full or read-only disk. The screen used to
    collapse this into "the password cannot be empty", which is wrong and
    unactionable -- the password was fine. `DiaryStore.saveFailed` is what
    actually carries this reason, the same signal `DiaryPage.qml` listens for
    when it is the one on screen; while a threshold covers the page, nothing
    was listening at all."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    def full_disk(target, blob):
        raise OSError("no space left on device")

    monkeypatch.setattr(diary_store, "_atomic_write", full_disk)

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    screen.setProperty("fresh", "nova")
    screen.setProperty("again", "nova")
    QMetaObject.invokeMethod(screen, "commit")
    _spin()

    assert screen.property("errorKey") == "saveFailed", (
        "a failed write was blamed on an empty password"
    )
    assert root.property("threshold") == "changePassword", "the screen left anyway"
    assert store.verifyPassword("segredo") is True, "the password changed anyway"
    assert store.verifyPassword("nova") is False


def test_a_stray_autosave_failure_does_not_touch_the_change_screen(tmp_path, ui):
    """Opening this screen does not stop the diary's autosave -- only
    `changePassword` does, and only for the moment it runs. An edit made just
    before opening the screen can leave a write in flight on the worker
    thread, and if that write fails, `DiaryStore.saveFailed` arrives here
    queued, whenever the worker gets to it, with nothing to do with anything
    typed on this screen. Without `awaitingChangeResult` this would have been
    shown -- and shaken for -- as if it were about a password just entered,
    while the screen sat open and idle."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)

    store.saveFailed.emit("saveFailed", "no space left on device")
    _spin()

    assert screen.property("errorKey") == "", (
        "a stray autosave failure reached the screen"
    )
    assert screen.property("confirming") is False, "the stray signal moved the step"


def test_changing_the_password_returns_to_the_diary_and_says_so(tmp_path, ui):
    """The only test here that hands `dismissed` a real, non-empty key -- every
    test before this task passed "". Two ways for that hand-over to be inert,
    and it had both, see `test_a_notice_left_by_a_screen_is_said_by_the_diary`
    above. Asserting `toastKey` alone would miss the second: the footer is
    painted at nought opacity, so a key set without the animation that raises
    it is a message nobody ever sees."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("meu texto secreto")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    screen.setProperty("fresh", "nova")
    screen.setProperty("again", "nova")
    QMetaObject.invokeMethod(screen, "commit")
    _spin(600)

    assert store.verifyPassword("nova") is True
    assert store.verifyPassword("segredo") is False
    assert root.property("threshold") == ""

    page = _find(root, _has_property("fontSize"))
    assert page is not None, "the diary never came back"
    assert page.property("toastKey") == "passwordChanged"
    assert store.currentText == "meu texto secreto"

    said = [
        child
        for child in _find_all(page, _has_property("text"))
        if child.property("text") in _wording("passwordChanged")
    ]
    assert len(said) == 1, f"expected the words once on the page, found {len(said)}"
    assert _until(lambda: said[0].property("opacity") > 0.5), (
        "the words are on the page, at an opacity that shows nobody anything"
    )


def test_clicking_the_advance_word_moves_to_the_new_password_step(tmp_path, ui):
    """`submit`/`commit` above are called by `QMetaObject.invokeMethod`, which
    proves the functions themselves are right but nothing about which word in
    the row calls which one -- see the same seam on the destroy screen,
    `test_clicking_the_advance_word_checks_the_password_first`."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    _click_word(root, "keepGoing")
    _spin()

    assert screen.property("confirming") is True, "the click did not advance the step"


def test_clicking_the_committing_word_changes_the_password(tmp_path, ui):
    """The other half of the same seam: the word that actually reseals the
    diary has to be the one bound to `commit`, and only a click aimed at its
    rendered label proves that."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("confirming") is True

    screen.setProperty("fresh", "nova")
    screen.setProperty("again", "nova")
    _click_word(root, "changeConfirm")
    _spin(600)

    assert store.verifyPassword("nova") is True, "the click did not reseal the diary"


def test_commit_before_confirming_does_nothing(tmp_path, ui):
    """`commit` is a public function and `confirming` a plain writable
    property, so a mis-wired signal is one line away from calling `commit`
    straight from the first step, before the current password was ever
    checked. The guard inside it is the only thing standing between that and
    an unconditional reseal."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    screen.setProperty("fresh", "nova")
    screen.setProperty("again", "nova")
    QMetaObject.invokeMethod(screen, "commit")
    _spin(600)

    assert screen.property("confirming") is False, "commit advanced the step by itself"
    assert store.verifyPassword("segredo") is True, "commit changed the password early"


def test_commit_re_checks_the_current_password(tmp_path, ui):
    """`confirming` alone is not enough of a guard: a signal wired straight to
    `commit` and skipping `submit` would need only `confirming` set by hand to
    reseal the diary under whatever sits in the fresh fields. `submit` does
    not clear `current.text` on success -- unlike the destroy screen's
    password field -- so the live text is there for `commit` to re-check
    against the store, and that is what this test proves is actually read."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("confirming") is True

    screen.setProperty("typed", "errada")
    screen.setProperty("fresh", "nova")
    screen.setProperty("again", "nova")
    QMetaObject.invokeMethod(screen, "commit")
    _spin(600)

    assert store.verifyPassword("segredo") is True, "commit changed the password anyway"


def test_going_back_after_a_mismatch_clears_the_stale_error(tmp_path, ui):
    """`back()` used to leave `errorKey` set when stepping away from the step
    that raised it, so "the passwords do not match" -- raised on the confirm
    step -- would still be sitting on screen after stepping back to the
    current-password step, under a field that has nothing to do with it."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    screen.setProperty("fresh", "uma")
    screen.setProperty("again", "outra")
    QMetaObject.invokeMethod(screen, "commit")
    _spin()
    assert screen.property("errorKey") == "passwordsDoNotMatch"

    QMetaObject.invokeMethod(screen, "back")
    _spin()

    assert screen.property("confirming") is False
    assert screen.property("errorKey") == "", "the stale error followed the step back"


def test_escape_backs_out_of_the_change_screen(tmp_path, ui):
    """Escape closes every other panel in this app; a real key event is what
    proves the `Shortcut` itself is wired -- calling `back()` by hand
    exercises the function but says nothing about whether Escape reaches it,
    see the same test on the destroy screen."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    screen = _open_change(root)
    screen.setProperty("typed", "segredo")
    QMetaObject.invokeMethod(screen, "submit")
    _spin()
    assert screen.property("confirming") is True

    _key_press(root, Qt.Key_Escape)
    _spin()
    assert screen.property("confirming") is False, "escape did not step back"

    _key_press(root, Qt.Key_Escape)
    _spin()
    assert root.property("threshold") == "", "escape did not leave"
    assert store.verifyPassword("segredo") is True, "backing out changed the password"


def test_a_notice_left_by_a_screen_is_said_by_the_diary(tmp_path, ui):
    """The hook task 6 hands "the password was changed" to, driven from here.

    Two ways for it to be inert, and it had both. The notice used to be written
    after the threshold was cleared -- but clearing it builds the page there and
    then, inside that statement, so the page read the empty value and the words
    were left on the window to be said by whatever page came next. And the
    footer is painted at nought opacity, so a key set without the animation
    that raises it is a message nobody ever sees.

    Hence both halves: the page has to carry the key, and the page has to be
    showing it. Driven through the screen's own `dismissed` rather than by
    setting the two properties from here, because the order in which they are
    set is the whole of the first half.
    """
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    page = _diary_page(root)
    QMetaObject.invokeMethod(page, "passwordChangeRequested")
    _spin()

    screen = _find(
        root, lambda child: "ChangePasswordScroll" in child.metaObject().className()
    )
    assert screen is not None, "the change-password screen never opened"

    QMetaObject.invokeMethod(screen, "dismissed", Q_ARG(str, "passwordChanged"))
    _spin()

    page = _diary_page(root)

    assert page.property("toastKey") == "passwordChanged", (
        "the page came back with nothing to say"
    )
    assert root.property("pendingNotice") == "", "the notice was left lying about"

    said = [
        child
        for child in _find_all(page, _has_property("text"))
        if child.property("text") in _wording("passwordChanged")
    ]
    assert len(said) == 1, f"expected the words once on the page, found {len(said)}"
    assert _until(lambda: said[0].property("opacity") > 0.5), (
        "the words are on the page, at an opacity that shows nobody anything"
    )
