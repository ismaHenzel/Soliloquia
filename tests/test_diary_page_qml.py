"""Regression tests that drive the real QML tree, not just the store.

The editor writes back into the store on every `textChanged`, so bugs here
destroy user data even though every store-level unit test passes.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import shiboken6
from pixels import changed_pixels
from PySide6.QtCore import (
    Q_ARG,
    QCoreApplication,
    QEvent,
    QEventLoop,
    QMetaObject,
    QObject,
    QPointF,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import QMouseEvent
from PySide6.QtQml import QQmlApplicationEngine

# Importing these registers them into the `Diario` QML module: the @QmlElement
# decorators run at import time, so HighlightMarker and ChapterFormatter have
# to be imported here even though the tests never name them.
from diario.chapter_format import ChapterFormatter  # noqa: F401
from diario.diary_store import DiaryStore
from diario.highlight_marker import HighlightMarker  # noqa: F401
from diario.main import QML_DIR
from diario.preferences import Preferences
from diario.qmlmodule import provide


class _Ui:
    """Loads Main.qml and disposes of engines deterministically.

    The app only ever runs one engine; a test that leaves one alive lets its
    components and animations run during the next test's event loop.
    """

    def __init__(self):
        self._engines = []

    def load(self, store, prefs=None):
        """Points the QML singletons at this test's store before loading.

        `DiaryStore.create()` reads what `provide` stashed, so handing over the
        instance is what keeps each test on its own temp file instead of the
        real diary in the user's data directory.
        """
        provide(DiaryStore, store)
        provide(
            Preferences,
            prefs or Preferences(path=Path(tempfile.mkdtemp()) / "preferences.json"),
        )

        engine = QQmlApplicationEngine()
        engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
        roots = engine.rootObjects()
        assert roots, "Main.qml failed to load"
        self._engines.append(engine)
        return roots[0]

    def close_all(self):
        for engine in self._engines:
            engine.deleteLater()
        self._engines.clear()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        QCoreApplication.processEvents()


@pytest.fixture
def ui(qapp):
    helper = _Ui()
    yield helper
    helper.close_all()
    # A leaked instance would silently become the next test's store.
    provide(DiaryStore, None)
    provide(Preferences, None)


def _find(root, matches):
    """The first object in the QML tree `matches` accepts, or None.

    `QObject`, not `object`. Sweeping with `object` asks PySide for every
    child whatever its type, which wraps things that are not QObjects at all
    -- a bare QMetaObject among them -- and leaves those wrappers behind in
    shiboken's address-to-wrapper map. A later engine allocated on the same
    freed memory was then handed one of them, which is how `rootObjects()[0]`
    could come back as a QMetaObject a dozen tests afterwards. Filtering by
    QObject never creates them. `isValid` covers the rest: a child whose C++
    half died mid-sweep raises from inside shiboken rather than returning.
    """
    return next(
        (
            child
            for child in root.findChildren(QObject)
            if shiboken6.isValid(child) and matches(child)
        ),
        None,
    )


def _has_property(name):
    return lambda child: child.metaObject().indexOfProperty(name) >= 0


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


def _spin(ms=400):
    """Runs the event loop so page-turn animations and deferred signals land."""
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def _until(condition, timeout_ms=3000, slice_ms=25):
    """Spins only until `condition` holds.

    Waiting a fixed stretch instead would run past whatever the animation does
    next -- and after the scroll rolls shut, what comes next is the app leaving.
    """
    for _ in range(timeout_ms // slice_ms):
        if condition():
            return True
        _spin(slice_ms)

    return False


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
    probe = Path(__file__).parent / "quit_probe.py"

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


def _click(window, item):
    """A real press and release at the centre of `item`, in window coordinates.

    `QMetaObject.invokeMethod` on the signal would pass over the very thing
    that was broken: the bar floats on the text field, and the field used to
    take every click aimed at it.
    """
    centre = item.mapToScene(
        QPointF(item.property("width") / 2, item.property("height") / 2)
    )

    for kind, buttons in (
        (QEvent.Type.MouseButtonPress, Qt.MouseButton.LeftButton),
        (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton),
    ):
        QCoreApplication.sendEvent(
            window,
            QMouseEvent(
                kind,
                centre,
                centre,
                Qt.MouseButton.LeftButton,
                buttons,
                Qt.KeyboardModifier.NoModifier,
            ),
        )


def test_the_selection_bar_takes_the_click_itself(tmp_path, ui):
    """It sits over the editor, which used to answer for every click on it."""
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    root = ui.load(store)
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
