"""The password scroll: the only screen reachable while the diary is locked."""

from helpers.qmltree import find, has_property, spin, until

from diario.bridge.diary_store import DiaryStore
from diario.bridge.preferences import Preferences


def find_picker(root):
    return find(root, has_property("languagesShown"))


def opened(tmp_path, ui, prefs=None):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store, prefs or Preferences(path=tmp_path / "preferences.json"))
    spin()

    return root, store


def test_the_language_is_offered_at_first_run(tmp_path, ui):
    root, _ = opened(tmp_path, ui)

    assert find_picker(root) is not None, "no language picker on the password scroll"


def test_the_language_is_offered_when_unlocking_too(tmp_path, ui):
    """It is the only screen reachable with the diary shut: someone who picked
    the wrong language must not have to unlock to fix the screen asking for
    the password."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.lock()
    root = ui.load(store, prefs)
    spin()

    assert find_picker(root) is not None, "no language picker when unlocking"


def test_choosing_a_language_retranslates_the_scroll(tmp_path, ui):
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    root, _ = opened(tmp_path, ui, prefs)
    subtitle = find(root, has_property("subtitleShown"))

    assert subtitle is not None, "the password scroll has no subtitle to read"
    assert subtitle.property("text") == "Crie a senha do seu diário"

    prefs.language = "en"

    assert until(lambda: subtitle.property("text") == "Create your diary's password")


def test_the_error_retranslates_without_being_provoked_again(tmp_path, ui):
    """The picker sits eight points under the red line. Someone who mistypes
    the password and then changes language must not be left with half a
    scroll in the old one until they submit again."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "en"
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    store.createPassword("segredo")
    store.lock()
    root = ui.load(store, prefs)
    spin()

    store.unlock("nao e essa")
    error = find(root, has_property("errorShown"))

    assert error is not None, "the password scroll has no error line to read"
    assert until(lambda: error.property("text") == "Wrong password")

    prefs.language = "pt"

    assert until(lambda: error.property("text") == "Senha incorreta")
