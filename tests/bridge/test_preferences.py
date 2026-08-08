import json

import pytest

from diario.bridge.preferences import (
    DEFAULT_FONT_SIZE,
    MAX_FONT_SIZE,
    MIN_FONT_SIZE,
    Preferences,
)
from diario.core.theme import LIGHT, NIGHT, defaults_for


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
    assert json.loads(prefs_file.read_text(encoding="utf-8"))["fontSize"] == 44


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
    [
        "",
        "not json",
        "{}",
        '{"fontSize": "big"}',
        '{"fontSize": null}',
        "[]",
        # Plain JSON, no exotic token: Python reads it as `inf`, and `int(inf)`
        # raises an OverflowError that used to come out of `__init__` whole.
        '{"fontSize": 1e400}',
        '{"fontSize": NaN}',
    ],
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


def test_the_appearance_survives_a_restart(prefs_file, qapp):
    first = Preferences(path=prefs_file)
    first.mode = NIGHT
    first.hand = "garamond"
    first.paperColor = "#101823"

    again = Preferences(path=prefs_file)
    assert (again.mode, again.hand, again.paperColor) == (NIGHT, "garamond", "#101823")


def test_each_mode_keeps_its_own_pair(prefs_file, qapp):
    """Coming back to daylight gives back the paper left there."""
    prefs = Preferences(path=prefs_file)
    prefs.paperColor = "#c8cbb0"
    prefs.mode = NIGHT
    assert prefs.paperColor == defaults_for(NIGHT)["paper"]

    prefs.paperColor = "#101823"
    prefs.mode = LIGHT
    assert prefs.paperColor == "#c8cbb0"


def test_the_palette_follows_the_paper(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    before = prefs.palette["roll"]
    prefs.paperColor = "#c8cbb0"
    assert prefs.palette["roll"] != before
    assert prefs.palette["paper"] == "#c8cbb0"


def test_an_old_file_with_only_a_font_size_still_loads(prefs_file, qapp):
    prefs_file.write_text('{"fontSize": 44}', encoding="utf-8")
    prefs = Preferences(path=prefs_file)
    assert prefs.fontSize == 44
    assert prefs.mode == LIGHT
    assert prefs.paperColor == defaults_for(LIGHT)["paper"]


def test_one_damaged_key_does_not_take_the_others_down(prefs_file, qapp):
    prefs_file.write_text(
        '{"fontSize": 44, "hand": 12, "mode": "roxo",'
        ' "light": {"paper": "azul", "pen": "#1f2a44"}}',
        encoding="utf-8",
    )
    prefs = Preferences(path=prefs_file)

    assert prefs.fontSize == 44  # the good one survives
    assert prefs.hand == "tangerine"  # the bad one falls back to the default
    assert prefs.mode == LIGHT
    assert prefs.paperColor == defaults_for(LIGHT)["paper"]
    assert prefs.penColor == "#1f2a44"  # e a boa ao lado dela


def test_half_a_colour_is_not_a_colour(prefs_file, qapp):
    """A field mid-keystroke must not repaint the page letter by letter."""
    prefs = Preferences(path=prefs_file)
    before = prefs.penColor
    prefs.penColor = "#2f3d2"
    assert prefs.penColor == before

    prefs.penColor = "#2f3d22"
    assert prefs.penColor == "#2f3d22"


def test_the_apparent_size_writes_through_to_the_stored_one(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.apparentFontSize = 20
    assert prefs.apparentFontSize == 20
    assert prefs.fontSize == 54


def test_the_file_holds_the_seven_settings_and_nothing_else(prefs_file, qapp):
    """The guard on the plain-text file sitting beside an encrypted diary.

    `preferences.json` is only defensible in the clear while nothing anyone
    wrote can reach it, and the whole of that promise is a dict literal in
    `_save`. So: exercise every setting the panel offers, then pin the shape.
    An eighth key here is a review, not a rebase.
    """
    prefs = Preferences(path=prefs_file)
    prefs.fontSize = 44
    prefs.hand = "caveat"
    prefs.tornEdges = False
    prefs.penColor = "#3a2418"
    prefs.paperColor = "#c8cbb0"
    prefs.mode = NIGHT
    prefs.paperColor = "#101823"
    prefs.language = "es"

    written = json.loads(prefs_file.read_text(encoding="utf-8"))

    assert set(written) == {
        "fontSize",
        "mode",
        "hand",
        "tornEdges",
        "language",
        LIGHT,
        NIGHT,
    }


def test_the_sheet_starts_torn(prefs_file, qapp):
    assert Preferences(path=prefs_file).tornEdges is True


def test_straight_edges_survive_a_restart(prefs_file, qapp):
    first = Preferences(path=prefs_file)
    first.tornEdges = False

    assert Preferences(path=prefs_file).tornEdges is False


def test_an_edge_setting_that_is_not_a_flag_falls_back(prefs_file, qapp):
    """A file holding "sim" there was not written by this program."""
    prefs_file.write_text('{"tornEdges": "sim", "fontSize": 44}', encoding="utf-8")
    prefs = Preferences(path=prefs_file)

    assert prefs.tornEdges is True
    assert prefs.fontSize == 44  # and the good key beside it survives


def test_the_hand_scales_the_rendered_size(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.fontSize = 38
    assert prefs.handPixelSize == 38  # tangerine is the ruler
    prefs.hand = "fell"
    assert prefs.handPixelSize == 21  # round(38 * 0.546)
    assert prefs.handFamily == "IM FELL English"


def test_the_language_follows_the_system_when_the_file_is_new(
    prefs_file, qapp, monkeypatch
):
    monkeypatch.setattr("diario.bridge.preferences.system_locale_name", lambda: "es_AR")

    assert Preferences(path=prefs_file).language == "es"


def test_an_unspoken_system_language_opens_in_english(prefs_file, qapp, monkeypatch):
    monkeypatch.setattr("diario.bridge.preferences.system_locale_name", lambda: "de_DE")

    assert Preferences(path=prefs_file).language == "en"


def test_the_language_survives_a_restart(prefs_file, qapp):
    first = Preferences(path=prefs_file)
    first.language = "es"

    assert Preferences(path=prefs_file).language == "es"


def test_a_stored_language_beats_the_system_one(prefs_file, qapp, monkeypatch):
    Preferences(path=prefs_file).language = "pt"
    monkeypatch.setattr("diario.bridge.preferences.system_locale_name", lambda: "en_US")

    assert Preferences(path=prefs_file).language == "pt"


def test_a_language_nobody_offers_falls_back(prefs_file, qapp, monkeypatch):
    monkeypatch.setattr("diario.bridge.preferences.system_locale_name", lambda: "en_US")
    prefs_file.write_text('{"language": "klingon"}', encoding="utf-8")

    assert Preferences(path=prefs_file).language == "en"


def test_setting_the_language_emits_the_change(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.language = "pt"
    seen = []
    prefs.languageChanged.connect(lambda: seen.append(prefs.language))
    prefs.language = "es"
    prefs.language = "es"  # unchanged: no second notification

    assert seen == ["es"]


def test_the_locale_follows_the_language(prefs_file, qapp):
    prefs = Preferences(path=prefs_file)
    prefs.language = "es"

    assert prefs.locale == "es_ES"


def test_every_language_is_offered_by_its_own_name(prefs_file, qapp):
    offered = Preferences(path=prefs_file).languages

    assert [entry["name"] for entry in offered] == [
        "Português",
        "English",
        "Español",
    ]
