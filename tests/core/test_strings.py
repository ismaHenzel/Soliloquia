import re
from pathlib import Path

import pytest

from diario.bridge.preferences import Preferences
from diario.bridge.strings import Strings
from diario.core.strings import (
    DATE_FORMATS,
    DEFAULT_LANGUAGE,
    LANGUAGES,
    MONTHS,
    TEXTS,
    format_date,
    language_by_id,
    language_for_locale,
    text_for,
)

SOURCE_DIR = Path(__file__).resolve().parents[2] / "src" / "diario"
QML_DIR = SOURCE_DIR / "qml"
STORE_FILE = SOURCE_DIR / "bridge" / "diary_store.py"

# What `DiaryStore` reports through `errorOccurred` and `saveFailed`. Named
# here so the extraction below cannot quietly stop finding anything -- and so
# that a report which stops being made is a failure rather than a silence.
STORE_KEYS = frozenset(
    {
        "wrongPassword",
        "emptyPassword",
        "corrupted",
        "readFailed",
        "saveFailed",
        "destroyFailed",
        "oldCopyNotRemoved",
    }
)


def test_the_three_languages_are_offered():
    assert [language["id"] for language in LANGUAGES] == ["pt", "en", "es"]


def test_every_language_names_itself_in_its_own_tongue():
    """A person who opened the app in Spanish by mistake has to recognise
    "Português" to find the way back."""
    assert [language["name"] for language in LANGUAGES] == [
        "Português",
        "English",
        "Español",
    ]


def test_the_tables_hold_exactly_the_same_keys():
    """What `lupdate` would have warned about, as a build failure instead."""
    expected = set(TEXTS[DEFAULT_LANGUAGE])
    for language, table in TEXTS.items():
        assert set(table) == expected, f"{language} does not match {DEFAULT_LANGUAGE}"


def test_every_language_has_months_a_date_format_and_phrases():
    """A fourth language with no `MONTHS` writes English months into an
    otherwise translated diary; with no `DATE_FORMATS` the lookup raises a
    `KeyError`, which `dateOf` does not catch and a binding would wear."""
    offered = {language["id"] for language in LANGUAGES}

    assert set(MONTHS) == set(DATE_FORMATS) == set(TEXTS) == offered


def test_no_phrase_is_left_empty():
    for language, table in TEXTS.items():
        for key, phrase in table.items():
            assert phrase.strip(), f"{language}.{key} is empty"


@pytest.mark.parametrize(
    "locale_name,expected",
    [
        ("pt_BR", "pt"),
        ("pt_PT", "pt"),
        ("en_US", "en"),
        ("en_GB", "en"),
        ("es_AR", "es"),
        ("es_ES", "es"),
        ("de_DE", "en"),
        ("ja_JP", "en"),
        ("", "en"),
        ("nonsense", "en"),
    ],
)
def test_the_system_locale_picks_a_language(locale_name, expected):
    """Anything the diary does not speak falls back to English, not Portuguese."""
    assert language_for_locale(locale_name) == expected


@pytest.mark.parametrize(
    "language,expected",
    [
        ("pt", "20 de julho de 2026"),
        ("es", "20 de julio de 2026"),
        ("en", "20 July 2026"),
    ],
)
def test_the_date_is_written_out_in_each_language(language, expected):
    assert format_date("2026-07-20", language) == expected


def test_a_language_that_left_the_project_falls_back():
    assert language_by_id("klingon")["id"] == DEFAULT_LANGUAGE
    assert language_by_id("")["id"] == DEFAULT_LANGUAGE


def test_every_key_the_qml_reaches_for_exists():
    """A typo in `Strings.text.x` renders empty and says nothing; this speaks."""
    used = set()
    for qml_file in QML_DIR.rglob("*.qml"):
        source = qml_file.read_text(encoding="utf-8")
        used |= set(re.findall(r"Strings\.text\.(\w+)", source))
        # `PasswordScroll` holds a key and binds the line to
        # `Strings.text[key]`, so the one key the QML names itself -- the
        # passwords that do not match -- is reached through no `Strings.text.x`
        # at all. Any `somethingKey = "x"` is a key by that convention.
        used |= set(re.findall(r'\w*Key\s*=\s*"(\w+)"', source))

    missing = used - set(TEXTS[DEFAULT_LANGUAGE])

    assert not missing, f"the QML asks for keys no table holds: {sorted(missing)}"


def test_every_key_the_store_reports_exists():
    """The other way a key reaches the screen, and the one no scan of the QML
    can see: `DiaryStore` emits `(key, detail)` and the two screens look the
    key up as `Strings.text[key]`. Rename one in the three tables and nothing
    else fails -- a full disk would show "undefined: No space left on device".
    """
    source = STORE_FILE.read_text(encoding="utf-8")
    emitted = set(re.findall(r'\.emit\("(\w+)"', source))

    assert emitted >= STORE_KEYS, (
        f"the store no longer reports {sorted(STORE_KEYS - emitted)}; "
        "if that is deliberate, say so in STORE_KEYS"
    )

    missing = emitted - set(TEXTS[DEFAULT_LANGUAGE])

    assert not missing, f"the store reports keys no table holds: {sorted(missing)}"


def test_text_for_an_unknown_language_falls_back():
    assert text_for("klingon") == TEXTS[DEFAULT_LANGUAGE]


def test_the_phrases_follow_the_chosen_language(tmp_path, qapp):
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    words = Strings(prefs)

    assert words.text["wrongPassword"] == "Senha incorreta"

    prefs.language = "en"

    assert words.text["wrongPassword"] == "Wrong password"


def test_changing_the_language_tells_the_bindings(tmp_path, qapp):
    """Without this the panel would keep its old words until something else
    happened to redraw it."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    words = Strings(prefs)
    seen = []
    words.textChanged.connect(lambda: seen.append(words.text["light"]))

    prefs.language = "es"

    assert seen == ["Luz"]


def test_the_date_is_asked_for_in_a_named_language(tmp_path, qapp):
    """The language is an argument so a QML binding depends on it: a Slot
    call registers no dependency, and the date would not retranslate."""
    prefs = Preferences(path=tmp_path / "preferences.json")
    words = Strings(prefs)

    assert words.dateOf("2026-07-20", "pt") == "20 de julho de 2026"
    assert words.dateOf("2026-07-20", "en") == "20 July 2026"


def test_a_date_that_is_not_one_comes_back_empty(tmp_path, qapp):
    """`currentDate` is "" before the diary is unlocked, and the page binds
    to it: a traceback out of a binding would take the screen with it."""
    words = Strings(Preferences(path=tmp_path / "preferences.json"))

    assert words.dateOf("", "pt") == ""
    assert words.dateOf("not-a-date", "pt") == ""


def test_the_already_open_warning_is_translated(tmp_path, qapp):
    """It is shown before the engine is up, and was the last Portuguese
    sentence left hard-coded."""
    from diario.bridge.preferences import Preferences
    from diario.main import already_open_message

    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "es"

    assert already_open_message(prefs) == (
        "O Diário Antigo ya está abierto en otra ventana."
    )
