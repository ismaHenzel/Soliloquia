"""Regression tests that drive the real QML tree, not just the store.

The editor writes back into the store on every `textChanged`, so bugs here
destroy user data even though every store-level unit test passes.
"""

import subprocess
import sys
from pathlib import Path

import pytest
from helpers.pixels import changed_pixels
from helpers.qmltree import click as _click
from helpers.qmltree import click_at as _click_at
from helpers.qmltree import cursor_at as _cursor_at
from helpers.qmltree import find as _find
from helpers.qmltree import find_all as _find_all
from helpers.qmltree import has_property as _has_property
from helpers.qmltree import spin as _spin
from helpers.qmltree import until as _until
from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QPointF, QRectF, QSizeF, Qt

from diario.bridge.diary_store import DiaryStore
from diario.bridge.preferences import Preferences


def _find_editor(root):
    """The diary TextArea (skips the attached-property helper object)."""
    return _find(
        root,
        lambda child: (
            "TextArea" in child.metaObject().className()
            and child.metaObject().indexOfProperty("readOnly") >= 0
        ),
    )


def _find_page(root):
    """The DiaryPage root, identified by the font-size knob it owns."""
    return _find(root, _has_property("fontSize"))


def _find_parchment(root):
    """The scroll, identified by the roller thickness it owns."""
    return _find(root, _has_property("rollerSize"))


def _find_password_screen(root):
    return _find(root, _has_property("registering"))


def _find_flickable(root):
    return _find(root, lambda child: "Flickable" in child.metaObject().className())


def _find_paper(root):
    """The parchment sheet itself: the only shader in the tree."""
    return _find(root, lambda child: "ShaderEffect" in child.metaObject().className())


def _rollers(parchment):
    """The scroll's two rolled ends, top one first."""
    return sorted(
        (c for c in parchment.findChildren(QObject) if _has_property("alongY")(c)),
        key=lambda roller: roller.property("y"),
    )


def _grips(parchment):
    """The invisible button over each rod, in the same order as the rods."""
    return sorted(
        (
            c
            for c in parchment.findChildren(QObject)
            if "RollerGrip" in c.metaObject().className()
        ),
        key=lambda grip: (grip.property("y"), grip.property("x")),
    )


def _find_shortcut(root, sequence):
    def bound_to_sequence(child):
        if "Shortcut" not in child.metaObject().className():
            return False

        # Shortcut exposes `sequence` and `sequences` as complementary
        # properties: whichever form the QML used, the other reads empty.
        bound = [str(s) for s in child.property("sequences") or []]
        single = child.property("sequence")
        if single is not None:
            bound.append(str(single))
        return sequence in bound

    return _find(root, bound_to_sequence)


def _find_edge_zones(root):
    """The two page-turn chevrons, keyed by the glyph they show."""
    return {
        zone.property("glyph"): zone
        for zone in root.findChildren(QObject)
        if _has_property("glyph")(zone)
    }


def _written_diary(tmp_path, text="meu texto secreto", today=None):
    """A sealed diary on disk holding `text`, ready to be unlocked with "segredo"."""
    path = tmp_path / "diary.enc"
    first = DiaryStore(data_file=path, today=today)
    first.createPassword("segredo")
    first.setCurrentText(text)
    first.finalize()
    return path


def _two_day_diary_path(tmp_path):
    """A sealed diary with a past page and today's, unlocked with "segredo"."""
    path = tmp_path / "diary.enc"
    first = DiaryStore(data_file=path, today="2026-07-18")
    first.createPassword("segredo")
    first.setCurrentText("página do passado")
    first.finalize()

    second = DiaryStore(data_file=path, today="2026-07-20")
    second.unlock("segredo")
    second.setCurrentText("página de hoje")
    second.finalize()
    return path


# --------------------------------------------------------------- persistence


def test_unlocking_does_not_erase_todays_text(tmp_path, ui):
    """The editor's construction-time empty `textChanged` must not reach the store."""
    store = DiaryStore(data_file=_written_diary(tmp_path))
    ui.load(store)

    assert store.unlock("segredo") is True
    assert store.currentText == "meu texto secreto"


def test_unlocked_page_shows_todays_text_on_screen(tmp_path, ui):
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)

    store.unlock("segredo")
    editor = _find_editor(root)
    assert editor is not None, "diary editor was never created"
    assert editor.property("text") == "meu texto secreto"


def test_text_survives_a_full_close_and_reopen(tmp_path, ui):
    """End-to-end: unlock through the UI, quit, and the text is still on disk."""
    path = _written_diary(tmp_path)

    store = DiaryStore(data_file=path)
    ui.load(store)
    store.unlock("segredo")
    store.finalize()
    ui.close_all()

    reopened = DiaryStore(data_file=path)
    assert reopened.unlock("segredo") is True
    assert reopened.currentText == "meu texto secreto"


def test_typing_still_reaches_the_store(tmp_path, ui):
    """The guard must not block real edits."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)

    store.createPassword("segredo")
    _find_editor(root).setProperty("text", "escrito agora")
    assert store.currentText == "escrito agora"


def test_visiting_a_past_page_does_not_clobber_today(tmp_path, ui):
    """Navigation reuses one editor widget, so the past page's text lands in it."""
    path = _written_diary(tmp_path, "página do passado", today="2026-07-18")

    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)

    store.unlock("segredo")
    editor = _find_editor(root)
    editor.setProperty("text", "página de hoje")
    assert store.currentText == "página de hoje"

    store.goPrevious()  # the app's turn animation syncs the editor
    _spin()
    assert editor.property("text") == "página do passado"

    store.goNext()
    _spin()
    assert store.currentText == "página de hoje"
    assert editor.property("text") == "página de hoje"


def test_edge_zones_turn_the_page(tmp_path, ui):
    """The chevrons are the only pointer route between pages."""
    path = _written_diary(tmp_path, "página do passado", today="2026-07-18")

    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")
    _spin(200)

    zones = _find_edge_zones(root)
    assert set(zones) == {"❮", "❯"}, f"expected two chevrons, got {list(zones)}"

    last = store.pageCount - 1
    assert store.currentIndex == last
    assert zones["❮"].property("enabled") is True
    assert zones["❯"].property("enabled") is False, "cannot go past today"

    QMetaObject.invokeMethod(zones["❮"], "activated")
    _spin()
    assert store.currentIndex == last - 1

    QMetaObject.invokeMethod(zones["❯"], "activated")
    _spin()
    assert store.currentIndex == last


# ------------------------------------------------------ closing the scroll


def test_both_scrolls_close_by_either_rod(tmp_path, ui):
    """Every rod is a grip, and every grip says what it does out loud."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)

    password = _find_parchment(_find_password_screen(root))
    store.createPassword("segredo")
    diary = _find_parchment(_find_page(root))

    for scroll in (password, diary):
        assert scroll.property("closable") is True
        grips = _grips(scroll)
        assert len(grips) == 2, f"expected a grip per rod, found {len(grips)}"
        assert all(grip.property("description") != "" for grip in grips)

    assert password.property("closeDescription") != diary.property("closeDescription")


def test_rolled_up_scroll_joins_its_two_rods(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")

    parchment = _find_parchment(_find_page(root))
    head, tail = _rollers(parchment)
    assert tail.property("y") > head.property("y") + head.property("height")

    parchment.setProperty("rollProgress", 1.0)
    assert tail.property("y") == pytest.approx(
        head.property("y") + head.property("height")
    )


def test_rolling_up_does_not_reflow_the_page(tmp_path, ui):
    """The text is meant to be covered, not squeezed: the layout must hold still."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 600)
    store.createPassword("segredo")
    _spin(200)

    page = _find_page(root)
    parchment = _find_parchment(page)
    paper, flick = _find_paper(page), _find_flickable(page)
    open_paper, open_flick = paper.property("height"), flick.property("height")
    assert open_flick > 0

    parchment.setProperty("rollProgress", 1.0)
    _spin(200)

    assert paper.property("height") < open_paper, "the paper never rolled up"
    assert flick.property("height") == open_flick


def test_rolling_up_actually_covers_the_page(tmp_path, ui):
    """A roll that moves properties but paints nothing passes every test above."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 600)

    store.createPassword("segredo")
    _spin(300)
    before = _grab(root)

    _find_parchment(_find_page(root)).setProperty("rollProgress", 1.0)
    _spin(300)
    covered = changed_pixels(before, _grab(root))

    assert covered > 50000, f"the scroll barely changed on screen: {covered} pixels"


@pytest.mark.parametrize("rod", [0, 1], ids=["upper rod", "lower rod"])
def test_closing_the_diary_scroll_locks_it(tmp_path, ui, rod):
    """The whole point: tapping a rod puts the diary away behind the password."""
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)
    store.unlock("segredo")
    _spin(200)

    grips = _grips(_find_parchment(_find_page(root)))
    QMetaObject.invokeMethod(grips[rod], "activated")
    _spin(1600)

    assert store.state == "locked"
    assert store.currentText == ""
    assert _find_password_screen(root) is not None


def test_a_rod_still_closes_the_diary_when_really_clicked(tmp_path, ui):
    """The test above taps the grip's signal; this one aims a press at the rod.

    `Parchment` now has a sheet that takes presses, and it lies under the two
    grips. A stacking order the other way round would leave the diary with no
    way to be shut and every test above still green.
    """
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)
    store.unlock("segredo")
    _spin(200)

    _click(root, _grips(_find_parchment(_find_page(root)))[0])

    assert _until(lambda: store.state == "locked"), "the rod did not answer the click"


def _scene_rect(item):
    return QRectF(
        item.mapToScene(QPointF(0, 0)),
        QSizeF(item.property("width"), item.property("height")),
    )


def _bare_sheet_over(panel, rod):
    """A point on `panel`'s bare paper lying over `rod`, in window coordinates.

    Across the roll it is the margin `Parchment` keeps clear of the content:
    nothing is ever drawn in there, so a press landing on it is a press on the
    sheet and on nothing else. Along the roll, the middle of what the two share.
    """
    sheet = _scene_rect(panel)
    margin = QRectF(sheet.x(), sheet.y(), sheet.width(), panel.property("crossMargin"))
    over = margin.intersected(_scene_rect(rod))

    assert not over.isEmpty(), (
        f"the panel's margin {margin} never reaches the rod at {_scene_rect(rod)}"
    )
    return over.center()


@pytest.mark.parametrize(
    "panel", ["viewNames", "swatchesShown"], ids=["search panel", "appearance panel"]
)
def test_a_panel_takes_the_clicks_on_its_own_paper(tmp_path, ui, panel):
    """Both panels lie over the rods that shut the diary and ask for the password.

    At the smallest window the app allows, which is where the two overlap most:
    the page keeps 95% of the height whatever the height is, so its rod stays 46
    points thick while the strip of desk above the panel shrinks away.
    """
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)
    store.unlock("segredo")
    _spin(200)

    root.setProperty("width", 640)
    root.setProperty("height", 480)
    assert _until(lambda: root.property("height") == 480)

    page = _find_page(root)
    scroll = _find_parchment(page)
    sliding = _find(page, _has_property(panel))
    assert sliding is not None, f"no panel in the tree owns {panel}"

    QMetaObject.invokeMethod(sliding, "toggle")
    assert _until(lambda: sliding.property("open") is True)
    _spin()

    _click_at(root, _bare_sheet_over(sliding, _rollers(scroll)[0]))
    _spin(200)

    assert scroll.property("closing") is False, "the click reached the diary's rod"
    assert store.state == "unlocked"


def test_the_pointer_reads_a_panel_as_paper_and_not_as_text(tmp_path, ui):
    """The other half of the same question -- see the selection bar's fix.

    Down the roll the appearance panel lies over the writing, and an I-beam
    there says the field below is still the thing under the pointer.
    """
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)
    store.unlock("segredo")
    _spin(200)

    page = _find_page(root)
    editor = _find_editor(page)
    settings = _find(page, _has_property("swatchesShown"))
    QMetaObject.invokeMethod(settings, "toggle")
    assert _until(lambda: settings.property("open") is True)
    _spin()

    # The strip of margin the panel keeps clear along the roll, halfway down it.
    corner = settings.mapToScene(QPointF(0, 0))
    paper = QPointF(
        corner.x()
        + settings.property("rollerSize")
        + settings.property("alongMargin") / 2,
        corner.y() + settings.property("height") / 2,
    )
    over = editor.mapFromScene(paper)
    assert 0 <= over.x() <= editor.property("width"), "the point misses the writing"
    assert 0 <= over.y() <= editor.property("height"), "the point misses the writing"

    assert _cursor_at(root, paper) == Qt.CursorShape.ArrowCursor


def test_the_password_form_is_dead_while_its_scroll_closes(tmp_path, ui):
    """An Enter landing mid-animation would unlock the diary on the way out."""
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)
    _spin(900)

    screen = _find_password_screen(root)
    field = _find(screen, _has_property("placeholderText"))
    assert field.property("enabled") is True

    QMetaObject.invokeMethod(_grips(_find_parchment(screen))[0], "activated")
    _spin(200)

    assert field.property("enabled") is False
    assert store.state == "locked", "the diary must not open on its way out"


def test_a_rod_tapped_mid_opening_still_closes_the_scroll(tmp_path, ui):
    """The password scroll unrolls on arrival; both animations drive rollProgress."""
    store = DiaryStore(data_file=_written_diary(tmp_path))
    root = ui.load(store)
    _spin(150)  # caught in the middle of the opening animation

    scroll = _find_parchment(_find_password_screen(root))
    assert 0 < scroll.property("rollProgress") < 1

    QMetaObject.invokeMethod(_grips(scroll)[0], "activated")

    assert _until(lambda: scroll.property("rollProgress") == 1.0), (
        "the entrance animation kept the scroll from closing"
    )


def test_closing_the_password_scroll_quits_the_application():
    """Nothing short of a real event loop proves the app leaves -- see quit_probe."""
    probe = Path(__file__).parent.parent / "helpers" / "quit_probe.py"

    run = subprocess.run(
        [sys.executable, str(probe)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )

    assert run.returncode == 0, run.stderr or run.stdout


# ---------------------------------------------------------------- appearance


def test_handwriting_is_black(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)

    store.createPassword("segredo")
    assert _find_editor(root).property("color").name() == "#000000"


def test_font_size_drives_the_editor(tmp_path, ui):
    prefs = Preferences(path=tmp_path / "preferences.json")
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store, prefs)

    store.createPassword("segredo")
    page, editor = _find_page(root), _find_editor(root)
    assert page.property("fontSize") == prefs.fontSize
    assert editor.property("font").pixelSize() == prefs.fontSize

    prefs.fontSize = 48
    assert editor.property("font").pixelSize() == 48


@pytest.mark.parametrize("sequence,direction", [("Ctrl++", 1), ("Ctrl+-", -1)])
def test_zoom_shortcuts_change_the_font_size(tmp_path, ui, sequence, direction):
    prefs = Preferences(path=tmp_path / "preferences.json")
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store, prefs)

    store.createPassword("segredo")
    shortcut = _find_shortcut(root, sequence)
    assert shortcut is not None, f"no shortcut bound to {sequence}"

    before = prefs.fontSize
    shortcut.activated.emit()
    assert (prefs.fontSize - before) * direction > 0
    assert _find_editor(root).property("font").pixelSize() == prefs.fontSize


@pytest.mark.parametrize(
    "sequence,limit_prop", [("Ctrl++", "maxFontSize"), ("Ctrl+-", "minFontSize")]
)
def test_zoom_shortcuts_stop_at_their_limit(tmp_path, ui, sequence, limit_prop):
    prefs = Preferences(path=tmp_path / "preferences.json")
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store, prefs)

    store.createPassword("segredo")
    shortcut = _find_shortcut(root, sequence)
    for _ in range(80):
        shortcut.activated.emit()
    assert prefs.fontSize == prefs.property(limit_prop)


def test_zoom_chosen_with_the_shortcut_comes_back_next_launch(tmp_path, ui):
    """The whole point of persisting: reopen and the diary is still zoomed."""
    prefs_path = tmp_path / "preferences.json"
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store, Preferences(path=prefs_path))

    store.createPassword("segredo")
    for _ in range(5):
        _find_shortcut(root, "Ctrl++").activated.emit()
    zoomed = _find_editor(root).property("font").pixelSize()
    store.finalize()
    ui.close_all()

    reopened = DiaryStore(data_file=tmp_path / "diary.enc")
    root2 = ui.load(reopened, Preferences(path=prefs_path))
    reopened.unlock("segredo")
    assert _find_editor(root2).property("font").pixelSize() == zoomed


def test_the_page_follows_the_chosen_paper(tmp_path, ui):
    """Theme is a mirror of Preferences now, not a table of constants."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    _spin()

    parchment = _find(_find_page(root), _has_property("rollerSize"))
    before = parchment.property("paperColor")

    prefs.paperColor = "#c8cbb0"
    assert _until(lambda: parchment.property("paperColor") != before)
    assert parchment.property("paperColor").name() == "#c8cbb0"


def test_the_editor_renders_at_the_hands_own_size(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    _spin()

    editor = _find_editor(root)
    prefs.fontSize = 38
    prefs.hand = "fell"
    assert _until(lambda: editor.property("font").pixelSize() == 21)
    assert editor.property("font").family() == "IM FELL English"


def test_diary_parchment_has_no_shadow(tmp_path, ui):
    """The wave print behind it should not be darkened by a fake cast shadow."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)

    store.createPassword("segredo")
    page = _find_page(root)  # the Loader keeps the password scroll alive briefly
    parchment = _find(page, _has_property("rollerSize"))

    assert parchment is not None, "no Parchment on the diary page"
    assert parchment.property("shadow") is False


def _grab(root):
    return root.grabWindow()


def test_highlight_is_actually_visible_on_screen(tmp_path, ui):
    """Every non-pixel test passed while the feature was invisible on screen.
    So this one looks at pixels."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 600)

    store.createPassword("segredo")
    _spin(200)
    _find_editor(root).setProperty(
        "text", "Hoje o mar estava alto e o vento vinha do norte."
    )
    _spin(300)
    before = _grab(root)

    store.toggleHighlight(0, 21)
    _spin(400)
    drawn = changed_pixels(before, _grab(root))

    assert drawn > 150, f"the underline drew almost nothing: {drawn} pixels changed"


def test_removing_a_highlight_restores_the_page(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 600)

    store.createPassword("segredo")
    _spin(200)
    _find_editor(root).setProperty(
        "text", "Hoje o mar estava alto e o vento vinha do norte."
    )
    _spin(300)
    clean = _grab(root)

    store.toggleHighlight(0, 21)
    _spin(400)
    drawn = changed_pixels(clean, _grab(root))

    store.toggleHighlight(0, 21)  # toggles back off
    _spin(400)
    left_over = changed_pixels(clean, _grab(root))

    # Measured against the underline itself rather than an absolute pixel
    # count, which a blinking text cursor is enough to break.
    assert left_over < drawn * 0.2, (
        f"{left_over} pixels still differ, underline was {drawn}"
    )


def test_past_pages_are_writable(tmp_path, ui):
    """Feature 3: a chapter begun yesterday still takes text today."""
    path = _written_diary(tmp_path, "página do passado", today="2026-07-18")
    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)

    store.unlock("segredo")
    store.goPrevious()
    _spin()

    editor = _find_editor(root)
    assert editor.property("readOnly") is False

    editor.setProperty("text", "reescrito hoje")
    assert store.currentText == "reescrito hoje"


def test_a_chapter_title_is_drawn_taller_than_the_body(tmp_path, ui):
    """A pixel check: the formatting can pass every property test and not show."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou naquela manha de marco")
    _spin()

    editor = _find_editor(root)
    before = editor.property("contentHeight")

    store.createChapter(5, 13)
    _spin()

    assert editor.property("contentHeight") > before


def test_revealing_a_passage_selects_it_after_the_page_turn(tmp_path, ui):
    path = _written_diary(tmp_path, "naquela manha de marco", today="2026-07-18")
    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")

    store.reveal("2026-07-18", 17, 22)
    editor = _find_editor(root)
    assert _until(lambda: editor.property("selectedText") == "marco")


def test_revealing_on_the_page_already_shown_still_selects(tmp_path, ui):
    """No page turn fires, so the pending reveal has to be applied directly."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("naquela manha de marco")
    _spin()

    store.reveal(store.writtenDates[0], 17, 22)
    editor = _find_editor(root)
    assert _until(lambda: editor.property("selectedText") == "marco")


def _find_selection_actions(root):
    return _find(
        root,
        lambda child: "SelectionActions" in child.metaObject().className(),
    )


def test_the_selection_bar_appears_only_with_a_selection(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    editor = _find_editor(root)
    actions = _find_selection_actions(root)
    assert actions is not None, "the selection bar was never created"
    assert actions.property("visible") is False

    editor.select(5, 13)
    assert _until(lambda: actions.property("visible") is True)


def test_the_selection_bar_takes_the_click_itself(tmp_path, ui):
    """It sits over the editor, which used to answer for every click on it."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    root = ui.load(store, prefs)
    root.setGeometry(0, 0, 1000, 700)

    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    editor = _find_editor(root)
    editor.select(5, 13)
    _spin()

    actions = _find_selection_actions(root)
    mark = _find(actions, lambda child: child.property("label") == "Marcar")
    assert mark is not None, "the selection bar has no Marcar option"

    _click(root, mark)
    _spin()

    assert store.currentHighlights == [[5, 13]]
    # The click must not have reached the field and moved the caret.
    assert editor.property("selectionStart") == 5
    assert editor.property("selectionEnd") == 13


def test_the_selection_bar_creates_a_chapter(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    _find_editor(root).select(5, 13)
    actions = _find_selection_actions(root)
    QMetaObject.invokeMethod(actions, "chapterRequested")

    assert store.currentChapterTitles == [[5, 13]]


def test_the_selection_bar_takes_a_chapter_back(tmp_path, ui):
    """A chapter made by mistake: select the title again and the same word
    that made it now offers to undo it."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    prefs.language = "pt"
    root = ui.load(store, prefs)
    root.setGeometry(0, 0, 1000, 700)

    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    editor = _find_editor(root)
    editor.select(5, 13)
    _spin()

    actions = _find_selection_actions(root)
    create = _find(actions, lambda child: child.property("label") == "Criar Capítulo")
    assert create is not None, "the bar never offered to create a chapter"

    _click(root, create)
    assert _until(lambda: store.currentChapterTitles == [[5, 13]])
    _spin()

    undo = _find(actions, lambda child: child.property("label") == "Desmarcar Capítulo")
    assert undo is not None, "the bar never offered to undo the chapter"

    _click(root, undo)
    assert _until(lambda: store.currentChapterTitles == [])
    assert editor.property("text") == "Hoje A VIAGEM comecou", "the words went too"


def test_the_bar_offers_the_undo_only_over_the_title(tmp_path, ui):
    """Selecting a sentence the chapter merely holds must not offer to take
    the chapter away -- only its own title does."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)

    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou bem")
    store.createChapter(5, 13)
    _spin()

    editor = _find_editor(root)
    actions = _find_selection_actions(root)

    editor.select(7, 11)  # inside the title
    assert _until(lambda: actions.property("chaptered") is True)

    editor.select(14, 21)  # inside the chapter, but not its title
    assert _until(lambda: actions.property("chaptered") is False)


def test_the_sheet_follows_the_edge_setting_and_the_panels_do_not(tmp_path, ui):
    """The setting speaks for the page being written on, not for the desk."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    _spin()

    parchment = _find_parchment(root)
    settings = _find(root, _has_property("swatchesShown"))
    assert parchment.property("tornEdges") is True

    prefs.tornEdges = False
    assert _until(lambda: parchment.property("tornEdges") is False)
    assert settings.property("tornEdges") is True, "the panel followed the page"


# -------------------------------------------------------------- desk tools


def _find_tools(root):
    """The two icons on the desk, left to right."""
    found = _find_all(root, lambda child: "DeskTool" in child.metaObject().className())

    return sorted(found, key=lambda tool: tool.mapToScene(QPointF(0, 0)).x())


def test_the_glasses_open_the_search_and_the_quill_the_appearance(tmp_path, ui):
    """Both panels had only ever been reachable by shortcut."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 700)
    store.createPassword("segredo")
    _spin()

    glasses, quill = _find_tools(root)
    filters = _find(root, _has_property("viewNames"))
    settings = _find(root, _has_property("swatchesShown"))

    _click(root, glasses)
    assert _until(lambda: filters.property("open") is True)
    assert settings.property("open") is False

    _click(root, quill)
    assert _until(lambda: settings.property("open") is True)
    assert _until(lambda: filters.property("open") is False)  # one panel at a time


def test_a_tool_takes_its_own_click_instead_of_turning_the_page(tmp_path, ui):
    """The page-turn strips run the height of the window, tools and all."""
    store = DiaryStore(data_file=tmp_path / "diary.enc", today="2026-07-20")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 700)
    store.createPassword("segredo")
    _spin()

    before = store.currentIndex
    glasses, _ = _find_tools(root)
    _click(root, glasses)
    _spin()

    assert store.currentIndex == before, "the click turned the page as well"


def test_the_tools_stay_off_the_sheet_at_the_narrowest_window(tmp_path, ui):
    """`Main.qml` allows 640, where the desk beside the scroll is 45 wide."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 640, 480)
    store.createPassword("segredo")
    assert _until(lambda: root.property("width") == 640)
    _spin()

    parchment = _find_parchment(root)
    sheet_left = parchment.mapToScene(QPointF(0, 0)).x()
    sheet_right = sheet_left + parchment.property("width")
    glasses, quill = _find_tools(root)

    assert (
        glasses.mapToScene(QPointF(glasses.property("width"), 0)).x() <= sheet_left
    ), "the glasses are drawn over the scroll"
    assert quill.mapToScene(QPointF(0, 0)).x() >= sheet_right, (
        "the quill is drawn over the scroll"
    )


def _mean_light(image, x, y, size=6):
    """Average brightness of a small square of a grab, 0-255."""
    total = 0
    for row in range(int(y), int(y) + size):
        for col in range(int(x), int(x) + size):
            colour = image.pixelColor(col, row)
            total += colour.red() + colour.green() + colour.blue()

    return total / (size * size * 3)


def test_a_tool_lays_a_dark_but_translucent_plate_on_the_desk(tmp_path, ui):
    """The glyph is gold line art on near-black wood, and was hard to find.

    The plate has to darken the desk to lift the glyph off it, and has to stay
    translucent: an opaque tile would be a widget dropped on a photograph.
    """
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 700)
    store.createPassword("segredo")
    _spin()

    glasses, _ = _find_tools(root)
    corner = glasses.mapToScene(QPointF(0, 0))
    # Just inside the plate, off the glyph the inset holds away from the edge.
    x, y = corner.x() + 1, corner.y() + 1

    plated = _mean_light(_grab(root), x, y)
    glasses.setProperty("visible", False)
    _spin(150)
    bare = _mean_light(_grab(root), x, y)
    glasses.setProperty("visible", True)

    assert plated < bare, "the plate does not darken the desk at all"
    assert plated > bare * 0.35, (
        f"the plate is all but opaque: {plated:.1f} against {bare:.1f} of bare desk"
    )


# ------------------------------------------------------- closing by the desk


def test_clicking_the_desk_closes_the_search_panel(tmp_path, ui):
    """Every other way out has to be known first; this one is just clicking off."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 700)
    store.createPassword("segredo")
    _spin()

    filters = _find(root, _has_property("viewNames"))
    QMetaObject.invokeMethod(filters, "toggle")
    assert _until(lambda: filters.property("open") is True)

    # The bare desk on the far side from the panel, clear of both tools.
    _click_at(root, QPointF(root.property("width") - 8, root.property("height") / 2))

    assert _until(lambda: filters.property("open") is False)


def test_clicking_the_desk_closes_the_appearance_panel(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 700)
    store.createPassword("segredo")
    _spin()

    settings = _find(root, _has_property("swatchesShown"))
    QMetaObject.invokeMethod(settings, "toggle")
    assert _until(lambda: settings.property("open") is True)

    _click_at(root, QPointF(8, root.property("height") / 2))

    assert _until(lambda: settings.property("open") is False)


@pytest.mark.parametrize(
    "panel", ["viewNames", "swatchesShown"], ids=["search panel", "appearance panel"]
)
def test_nothing_inside_a_panel_closes_it(tmp_path, ui, panel):
    """A tap reaches the dismissal under the sheet as well as the control above.

    So anything in the panel that holds no exclusive grab -- the gap between
    two tabs, a row's padding, the margin around a swatch -- put the panel away
    the moment it was used. Clicking one point in the middle missed it: the
    centre happened to land on a control that does grab. This walks the panel.
    """
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    scroll = _find(root, _has_property(panel))
    QMetaObject.invokeMethod(scroll, "toggle")
    assert _until(lambda: scroll.property("open") is True)
    _spin()

    children = [
        child
        for child in scroll.findChildren(QObject)
        if child.property("visible") is True
        and (child.property("width") or 0) > 4
        and (child.property("height") or 0) > 4
    ]
    assert len(children) > 10, f"only {len(children)} children to click -- probe broken"

    closed_by = []
    clicked = 0
    for child in children:
        # Hammering every control in turn eventually reaches the main sheet's
        # rods through the panel and rolls the diary shut, taking the page with
        # it. That is the probe's doing and not what this test is about -- one
        # click on any of these leaves the diary open -- so the walk stops
        # there and judges what it managed to reach.
        try:
            if scroll.property("open") is False:
                QMetaObject.invokeMethod(scroll, "toggle")
                _until(lambda: scroll.property("open") is True)
                _spin(150)
            centre = child.mapToScene(
                QPointF(child.property("width") / 2, child.property("height") / 2)
            )
        except RuntimeError:
            break

        _click_at(root, centre)
        _spin(120)
        try:
            still_open = scroll.property("open")
        except RuntimeError:
            break

        clicked += 1
        if still_open is False:
            closed_by.append(child.metaObject().className())

    assert clicked >= 10, f"only {clicked} controls were reached -- the walk broke"
    assert closed_by == [], (
        f"clicking these put the panel away: {sorted(set(closed_by))}"
    )


def test_clicking_the_page_itself_leaves_the_panel_open(tmp_path, ui):
    """Only bare desk dismisses. The sheet is where the writing is, and a stray
    click on it while browsing should not also be an instruction."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    filters = _find(root, _has_property("viewNames"))
    QMetaObject.invokeMethod(filters, "toggle")
    assert _until(lambda: filters.property("open") is True)
    _spin()

    sheet = _find_parchment(root)
    # Right of the panel, so this is sheet and nothing else.
    on_paper = sheet.mapToScene(
        QPointF(sheet.property("width") * 0.8, sheet.property("height") / 2)
    )
    _click_at(root, on_paper)
    _spin()

    assert filters.property("open") is True, "the page put the panel away"


def test_the_desk_does_not_swallow_clicks_when_no_panel_is_open(tmp_path, ui):
    """The layer only lives while browsing; otherwise the chevron owns the edge.

    `test_edge_zones_turn_the_page` calls `activated` directly, so it would go
    on passing with a transparent sheet parked over the whole desk. This one
    clicks, which is the thing that would break.
    """
    path = _written_diary(tmp_path, "página do passado", today="2026-07-18")

    store = DiaryStore(data_file=path, today="2026-07-20")
    root = ui.load(store)
    root.setGeometry(0, 0, 1000, 700)
    store.unlock("segredo")
    _spin(200)

    last = store.pageCount - 1
    assert store.currentIndex == last

    _click(root, _find_edge_zones(root)["❮"])

    assert _until(lambda: store.currentIndex == last - 1), (
        "the click never reached the page-turn strip"
    )


# ------------------------------------------------------------- filter panel


def _find_filters(root):
    return _find(root, _has_property("viewNames"))


def test_ctrl_p_opens_and_closes_the_panel(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    _spin()

    filters = _find_filters(root)
    assert filters is not None, "the filter panel was never created"
    assert filters.property("open") is False

    shortcut = _find_shortcut(root, "Ctrl+P")
    assert shortcut is not None, "Ctrl+P is not bound"
    QMetaObject.invokeMethod(filters, "toggle")

    assert _until(lambda: filters.property("open") is True)
    assert _until(lambda: filters.property("x") > -filters.property("width"))


def test_the_open_panel_takes_the_arrow_keys_from_the_pages(tmp_path, ui):
    store = DiaryStore(data_file=_two_day_diary_path(tmp_path), today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")
    _spin()

    filters = _find_filters(root)
    QMetaObject.invokeMethod(filters, "toggle")
    _spin()

    was = store.currentIndex
    QMetaObject.invokeMethod(filters, "step", Q_ARG("QVariant", 1))

    assert filters.property("view") == 1
    assert store.currentIndex == was


# ------------------------------------------------------------------ calendar


def _find_calendar(root):
    return _find(root, _has_property("writtenSet"))


def test_the_calendar_knows_which_days_were_written(tmp_path, ui):
    store = DiaryStore(data_file=_two_day_diary_path(tmp_path), today="2026-07-20")
    root = ui.load(store)
    store.unlock("segredo")
    _spin()

    calendar = _find_calendar(root)
    assert calendar is not None, "the calendar pane was never created"
    written = calendar.property("writtenSet").toVariant()

    assert written.get("2026-07-18") is True
    assert written.get("2026-07-19") is None


# ------------------------------------------------------- word and chapter views


def _find_chapter_pane(root):
    return _find(root, _has_property("chapters"))


def test_the_chapter_pane_lists_a_chapter_made_on_the_page(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("Hoje A VIAGEM comecou")
    _spin()

    store.createChapter(5, 13)
    pane = _find_chapter_pane(root)
    assert pane is not None, "the chapter pane was never created"

    assert _until(lambda: len(pane.property("chapters")) == 1)
    assert pane.property("chapters")[0]["title"] == "A VIAGEM"


def test_a_search_result_reveals_the_passage(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
    store.createPassword("segredo")
    store.setCurrentText("naquela manha de marco")
    _spin()

    found = store.findText("marco")
    assert len(found) == 1

    store.reveal(found[0]["date"], found[0]["start"], found[0]["end"])
    editor = _find_editor(root)
    assert _until(lambda: editor.property("selectedText") == "marco")
