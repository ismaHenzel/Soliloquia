"""The appearance panel: the scroll on the right-hand edge."""

import math

import pytest
from helpers.qmltree import find, has_property, spin, until
from PySide6.QtCore import Q_ARG, QMetaObject, QPointF

from diario.bridge.diary_store import DiaryStore
from diario.bridge.preferences import Preferences
from diario.core.theme import HANDS, LIGHT, NIGHT


def find_settings(root):
    return find(root, has_property("swatchesShown"))


def find_filters(root):
    return find(root, has_property("viewNames"))


def opened(tmp_path, ui):
    store = DiaryStore(data_file=tmp_path / "diary.enc")
    prefs = Preferences(path=tmp_path / "preferences.json")
    root = ui.load(store, prefs)
    store.createPassword("segredo")
    spin()

    return root, prefs


def test_the_panel_opens_and_closes(tmp_path, ui):
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    assert settings is not None, "the appearance panel was never created"
    assert settings.property("open") is False

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    assert until(lambda: settings.property("x") < root.property("width"))

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is False)
    assert until(lambda: settings.property("x") >= root.property("width"))


def test_opening_one_panel_closes_the_other(tmp_path, ui):
    """Both cover the page-turn zones; two at once is two ways to be lost.

    Both directions, because they are two separate handlers: opening the
    appearance panel over the search one is the `Ctrl+,` path, and opening the
    search panel over the appearance one is the `Ctrl+P` path.
    """
    root, _ = opened(tmp_path, ui)
    settings, filters = find_settings(root), find_filters(root)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)

    QMetaObject.invokeMethod(filters, "toggle")
    assert until(lambda: filters.property("open") is True)
    assert settings.property("open") is False

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    assert filters.property("open") is False


def test_choosing_night_reaches_the_preferences(tmp_path, ui):
    root, prefs = opened(tmp_path, ui)
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "chooseMode", Q_ARG("QVariant", NIGHT))
    assert until(lambda: prefs.mode == NIGHT)
    assert prefs.palette["paper"] == "#302414"

    QMetaObject.invokeMethod(settings, "chooseMode", Q_ARG("QVariant", LIGHT))
    assert until(lambda: prefs.mode == LIGHT)


def test_choosing_straight_edges_reaches_the_preferences(tmp_path, ui):
    root, prefs = opened(tmp_path, ui)
    settings = find_settings(root)

    assert prefs.tornEdges is True, "the diary should open on the torn sheet"

    QMetaObject.invokeMethod(settings, "chooseEdges", Q_ARG("QVariant", False))
    assert until(lambda: prefs.tornEdges is False)

    QMetaObject.invokeMethod(settings, "chooseEdges", Q_ARG("QVariant", True))
    assert until(lambda: prefs.tornEdges is True)


def test_the_size_stepper_shows_the_menu_scale(tmp_path, ui):
    """The panel speaks 14; the disk keeps 38."""
    root, prefs = opened(tmp_path, ui)
    stepper = find(root, lambda child: "SizeStepper" in child.metaObject().className())

    assert stepper is not None, "the size stepper was never created"
    assert stepper.property("value") == prefs.apparentFontSize

    prefs.apparentFontSize = 20
    assert until(lambda: stepper.property("value") == 20)
    assert prefs.fontSize == 54


def find_hands(root):
    return find(root, has_property("rowsShown"))


def test_the_hand_list_rolls_instead_of_growing(tmp_path, ui):
    """Every hand added must cost the panel nothing: the list keeps its height
    and rolls the rest of the names past."""
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    spin()

    hands = find_hands(root)
    assert hands is not None, "the hand list was never created"
    assert hands.property("contentHeight") > hands.property("height") + 0.5, (
        f"the list shows all {hands.property('contentHeight'):.1f} points it holds,"
        " so nothing is capped and the next hand will make the panel taller"
    )

    # Capped, not crushed: the names still have to be legible where they show.
    assert hands.property("height") > 2 * hands.property("rowPitch")


def test_the_chosen_hand_is_rolled_into_view(tmp_path, ui):
    """A hand chosen and then not shown is a hand someone will choose twice."""
    root, prefs = opened(tmp_path, ui)
    settings = find_settings(root)

    prefs.hand = HANDS[-1]["id"]  # the last of them, past what the list shows
    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    spin()

    hands = find_hands(root)
    assert until(lambda: hands.property("contentY") > 0), "the list never rolled"

    bottom = hands.property("contentY") + hands.property("height")
    assert bottom <= hands.property("contentHeight") + 0.5, "it rolled past the end"


def _items(item, found=None):
    """Every item under `item` in the visual tree.

    `findChildren` is the wrong sweep here: it follows QObject parents, and a
    Repeater's delegates are laid out in an item that is not their parent.
    """
    if found is None:
        found = []

    for child in item.childItems():
        found.append(child)
        _items(child, found)

    return found


def _rows_of(settings):
    """The layout of the rows, and each row as its name and its control.

    The rows are one two-column `GridLayout`, and a row is a `RowLabel` in the
    left-hand column followed by whatever that row lets you choose in the
    right-hand one. Not every child is half of a pair, though: the rule that
    says the panel stops being about how the diary looks lies across both
    columns on its own. So the pairing follows the names rather than counting
    the children two at a time -- which is what it did, and what a row of one
    item broke, taking three tests with it and saying nothing about the panel.

    What is not in a pair still has to be a thing that spans both columns: an
    item dropped into the grid with no name beside it would otherwise be
    skipped in silence, and it is the layout going wrong that these tests are
    here to catch.
    """
    grid = find(settings, lambda c: "GridLayout" in c.metaObject().className())
    assert grid is not None, "the rows are not laid out in a GridLayout"

    children = grid.childItems()
    heads = [
        index
        for index, child in enumerate(children)
        if child.metaObject().className() == "RowLabel"
    ]
    assert heads, "the rows have no names at all"

    pairs = []
    for index in heads:
        assert index + 1 < len(children), (
            f"{children[index].property('text')} names a row with nothing in it"
        )

        control = children[index + 1]
        assert control.metaObject().className() != "RowLabel", (
            f"two names and no control between them:"
            f" {children[index].property('text')} then {control.property('text')}"
        )

        pairs.append((children[index], control))

    spare = set(range(len(children))) - set(heads) - {index + 1 for index in heads}
    for index in sorted(spare):
        child = children[index]
        assert child.property("width") >= grid.property("width") - 0.5, (
            f"a {child.metaObject().className()} sits among the rows with no name"
            f" beside it and without spanning both columns"
        )

    return grid, pairs


@pytest.mark.parametrize(
    ("window_width", "window_height"), [(1000, 800), (640, 800), (640, 480)]
)
def test_nothing_in_the_panel_is_painted_over_its_neighbour(
    tmp_path, ui, window_width, window_height
):
    """Every label and every control fits the room left beside it.

    The panel is lettered in the diary's own hand, so a label is as wide as the
    chosen hand makes it -- and nothing clips it: `Parchment` only clips while
    it is rolling shut. A row that does not fit is not truncated, it is painted
    across whatever is beside it, which is why this measures rather than reads.

    The room beside it, and never its own size. Now that the rows are a
    `GridLayout` held at its own implicit width, the layout hands every item
    exactly the size that item asked for, so "is this control narrower than it
    wants" is a question that can no longer come out yes. The check that used
    to ask it asked it of the old `holder`, which filled the row and so could
    be squeezed along with the panel; both are gone, and with them per-control
    detection of a *local* squeeze. Nothing here would now catch one control
    mis-sized on its own -- by a `Layout.maximumWidth` or a `columnSpan` added
    later, say. What replaces it catches the squeeze at its source instead, by
    measuring each control against the sheet it has to fit across, which is
    what was really failing when the wells were last painted over the rod.

    Both ends of the range a window can be dragged to. The squeeze used to sit
    between them: the panel's 44% share was enough at the 1000 the diary opens
    at and short of the wells at the 640 `Main.qml` allows, so only one of the
    two ever caught a missing floor. Since the seventh row the share is short at
    both -- by roughly 20 points at 1000 and 175 at 640 -- and it is the floor
    that carries the panel at either end. The eighth row costs the width
    nothing: two words in a column are narrower than the row of three language
    names that already sets the floor.

    And both axes, because the panel can be squeezed on either: six rows wanted
    the whole 428 points the floor left them at the 480 `Main.qml` also allows,
    and the eight there are now want 597 of the 432, so what does not fit has to
    roll rather than spill.
    """
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    root.setProperty("width", window_width)
    root.setProperty("height", window_height)
    assert until(lambda: root.property("width") == window_width)
    assert until(lambda: root.property("height") == window_height)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    spin()

    grid, pairs = _rows_of(settings)
    assert len(pairs) == 8, (
        f"expected the seven settings and the diary itself, found {len(pairs)}"
    )

    roll = grid.parentItem().parentItem()  # the contentItem, then the Flickable

    # Half a point of slack: the layout rounds, the text engine does not.
    overflowing = []
    for label, control in pairs:
        # The label's room is the left-hand column, which ends where the
        # controls begin: a name that reaches past it is painted on the control
        # beside it, and reading the label's own width would never say so.
        column = control.property("x") - label.property("x")
        column -= grid.property("columnSpacing")

        # The control's room is whatever the sheet still has to the right of
        # where that column left off. The sheet does clip sideways, so an
        # overrun is not painted over the rod -- but sideways is not where
        # anyone thinks to look for the rest of a row, so across the sheet the
        # width floor has to be enough on its own.
        across = roll.property("width") - control.property("x")

        for what, wanted, given in (
            ("the label", label.property("contentWidth"), column),
            ("its control", control.property("implicitWidth"), across),
        ):
            if wanted > given + 0.5:
                overflowing.append(
                    f"{label.property('text')}: {what} wants {wanted:.1f}"
                    f" and was given {given:.1f}"
                )

    # The rows together, not only one at a time: a layout squeezed shorter than
    # the sum of its rows used to spill past the sheet even when every row it
    # held was handed the height it asked for. It rolls now, so what has to
    # hold is that the roll reaches every row and hides the ones it cannot
    # show -- an unclipped roll paints them over the rod just the same.
    wanted = grid.property("implicitHeight")

    if wanted > roll.property("contentHeight") + 0.5:
        overflowing.append(
            f"the roll carries {roll.property('contentHeight'):.1f} points of the"
            f" {wanted:.1f} the rows want, so the last of them is out of reach"
        )

    if wanted > roll.property("height") + 0.5 and not roll.property("clip"):
        overflowing.append(
            f"the rows want {wanted:.1f} down a sheet"
            f" {roll.property('height'):.1f} tall and nothing clips them"
        )

    assert not overflowing, "; ".join(overflowing)


@pytest.mark.parametrize(
    ("language", "night"), [("pt", "Noturno"), ("en", "Night"), ("es", "Nocturno")]
)
def test_the_longest_mode_name_stays_on_screen(tmp_path, ui, language, night):
    """The night mode's name stays inside the sheet, in all three languages.

    Not the widest thing the panel letters -- "Pergaminho" is wider, and the
    language row letters "Português" whatever language is in force -- nor what
    now ends furthest across, which is that row of three language names. It is
    the word this panel has been watched with since its width was floored, and
    it is kept, and kept named rather than searched for: a sweep for the widest
    text on the panel would also turn up the hand names, which the hand list
    clips on purpose and which would fail this for no reason.

    Named in each of the three, because the panel speaks three now: a test that
    goes looking for a word has to say which language it expects it in.
    """
    root, prefs = opened(tmp_path, ui)
    prefs.language = language
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    spin()

    grid, _ = _rows_of(settings)
    noturno = next(i for i in _items(settings) if i.property("text") == night)
    edge = QPointF(noturno.property("width"), 0)

    assert noturno.property("contentWidth") <= noturno.property("width") + 0.5

    # Inside the sheet, not merely inside the window: past the writing area is
    # already over the rod, which is on screen and still wrong.
    written = noturno.mapToItem(grid, edge).x()
    assert written <= grid.property("width") + 0.5, (
        f"the name runs to {written:.1f} on a sheet {grid.property('width'):.1f} wide"
    )
    assert noturno.mapToScene(edge).x() <= root.property("width")


def test_the_language_row_is_offered(tmp_path, ui):
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    assert find(settings, has_property("panelLanguagesShown")) is not None, (
        "the appearance panel offers no language"
    )


def test_the_panel_retranslates_when_the_language_changes(tmp_path, ui):
    root, prefs = opened(tmp_path, ui)
    prefs.language = "pt"
    settings = find_settings(root)

    assert until(lambda: settings.property("labelsShown")[0] == "Luz")

    prefs.language = "en"

    assert until(lambda: settings.property("labelsShown")[0] == "Light")


def test_the_label_column_is_measured_rather_than_written_down(tmp_path, ui):
    """The controls all start on one line, and where that line falls is asked
    of the labels instead of written down.

    It used to be written down: a measured 96, the width of "Pergaminho" in
    Tangerine bold 28. A measurement of one language's glyphs stops being true
    the moment there is a second language, and it fails in both directions --
    too narrow and the name is painted straight across the control beside it,
    too wide and there is a ragged gap nobody chose. So all three are checked,
    and what is checked is that the column is exactly as wide as the widest
    name standing in it. A column pinned to a constant is only ever
    accidentally that wide, and never in three languages at once.

    Twice over, and the second time without arithmetic: the exact check leans
    on the layout rounding a fractional width up to the whole point, and if
    some other Qt or some other screen ever rounded it another way this would
    go red over nothing at all. So the columns the three languages produce are
    also simply compared with each other. Three different numbers is a column
    that followed the names; one number three times is a column that was
    written down, whatever the rounding did.
    """
    root, prefs = opened(tmp_path, ui)
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)

    measured = {}

    for language in ("pt", "en", "es"):
        prefs.language = language
        spin()

        grid, pairs = _rows_of(settings)
        starts = {round(control.property("x"), 1) for _, control in pairs}
        assert len(starts) == 1, (
            f"in {language} the controls start on {len(starts)} different lines"
        )

        column = starts.pop() - min(label.property("x") for label, _ in pairs)
        widest = max(label.property("contentWidth") for label, _ in pairs)

        # The whole point up, not half a point either way: the layout lays out
        # on whole points and the text engine measures in fractions of one, so
        # the column is the widest name rounded up and never anything else.
        wanted = math.ceil(widest) + grid.property("columnSpacing")

        assert column == pytest.approx(wanted, abs=0.5), (
            f"in {language} the labels are given {column:.1f} points for a widest"
            f" name of {widest:.1f}"
        )

        measured[language] = column

    assert len(set(measured.values())) == 3, (
        f"the column comes to {measured}, so it is not following the names"
    )


def _centre_colour(root):
    """The colour at the middle of the window, as the window actually grabbed.

    Not at the middle of a size this test never asserted it got. Outside the
    image `pixelColor` returns an invalid colour, which reads as black, and two
    black samples would make a beige page that never changed look exactly like
    one that went dark -- a coordinate that quietly falls off the edge is a
    coordinate that proves nothing.
    """
    grab = root.grabWindow()
    assert grab.width() > 0 and grab.height() > 0, "the window grabbed nothing"

    return grab.pixelColor(grab.width() // 2, grab.height() // 2)


def test_the_parchment_actually_goes_dark(tmp_path, ui):
    """The only test that catches a stale parchment.frag.qsb: ignored uniforms
    compile perfectly and go on painting beige."""
    root, prefs = opened(tmp_path, ui)

    before = _centre_colour(root)
    prefs.mode = NIGHT
    spin()
    after = _centre_colour(root)

    assert before.lightness() - after.lightness() > 80, (
        f"the page went from {before.name()} to {after.name()}"
    )
