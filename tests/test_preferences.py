import json

import pytest

from diario.preferences import (
    DEFAULT_FONT_SIZE,
    MAX_FONT_SIZE,
    MIN_FONT_SIZE,
    Preferences,
)


@pytest.fixture
def prefs_file(tmp_path):
    return tmp_path / "preferences.json"


def test_defaults_when_no_file_exists(prefs_file, qapp):
    assert Preferences(path=prefs_file).fontSize == DEFAULT_FONT_SIZE


def test_font_size_survives_a_restart(prefs_file, qapp):
    first = Preferences(path=prefs_file)
    first.fontSize = 52
    assert Preferences(path=prefs_file).fontSize == 52


def test_font_size_is_written_in_the_clear(prefs_file, qapp):
    Preferences(path=prefs_file).fontSize = 44
    assert json.loads(prefs_file.read_text(encoding="utf-8")) == {"fontSize": 44}


def test_setting_font_size_emits_the_change(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    seen = []
    prefs.fontSizeChanged.connect(lambda: seen.append(prefs.fontSize))
    prefs.fontSize = 40
    prefs.fontSize = 40  # unchanged: no second notification
    assert seen == [40]


@pytest.mark.parametrize(
    "value,expected",
    [
        (999, MAX_FONT_SIZE),
        (1, MIN_FONT_SIZE),
        (MAX_FONT_SIZE, MAX_FONT_SIZE),
        (MIN_FONT_SIZE, MIN_FONT_SIZE),
    ],
)
def test_font_size_is_clamped(prefs_file, qapp, value, expected):
    prefs = Preferences(path=prefs_file)
    prefs.fontSize = value
    assert prefs.fontSize == expected


@pytest.mark.parametrize(
    "contents",
    ["", "not json", "{}", '{"fontSize": "big"}', '{"fontSize": null}', "[]"],
)
def test_damaged_file_falls_back_to_the_default(prefs_file, qapp, contents):
    prefs_file.write_text(contents, encoding="utf-8")
    assert Preferences(path=prefs_file).fontSize == DEFAULT_FONT_SIZE


def test_out_of_range_stored_value_is_clamped_on_load(prefs_file, qapp):
    prefs_file.write_text('{"fontSize": 500}', encoding="utf-8")
    assert Preferences(path=prefs_file).fontSize == MAX_FONT_SIZE


def test_unwritable_location_does_not_raise(tmp_path, qapp):
    """A read-only home must never break writing in the diary."""
    prefs = Preferences(path=tmp_path / "missing-dir" / "sub")
    (tmp_path / "missing-dir").write_text("I am a file, not a directory")
    prefs.fontSize = 50
    assert prefs.fontSize == 50  # kept in memory even though the save failed
