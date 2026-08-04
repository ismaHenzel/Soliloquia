import re
from pathlib import Path

import pytest

from diario.strings import (
    DEFAULT_LANGUAGE,
    LANGUAGES,
    TEXTS,
    format_date,
    language_by_id,
    language_for_locale,
    text_for,
)

QML_DIR = Path(__file__).resolve().parents[1] / "src" / "diario" / "qml"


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


def test_a_hand_that_left_the_project_falls_back():
    assert language_by_id("klingon")["id"] == DEFAULT_LANGUAGE
    assert language_by_id("")["id"] == DEFAULT_LANGUAGE


def test_every_key_the_qml_reaches_for_exists():
    """A typo in `Strings.text.x` renders empty and says nothing; this speaks."""
    used = set()
    for qml_file in QML_DIR.glob("*.qml"):
        source = qml_file.read_text(encoding="utf-8")
        used |= set(re.findall(r"Strings\.text\.(\w+)", source))

    missing = used - set(TEXTS[DEFAULT_LANGUAGE])

    assert not missing, f"the QML asks for keys no table holds: {sorted(missing)}"


def test_text_for_an_unknown_language_falls_back():
    assert text_for("klingon") == TEXTS[DEFAULT_LANGUAGE]
