"""The appearance panel: the scroll on the right-hand edge."""

import pytest
from PySide6.QtCore import Q_ARG, QMetaObject, QPointF
from qmltree import find, has_property, spin, until

from diario.diary_store import DiaryStore
from diario.preferences import Preferences
from diario.theme import HANDS, LIGHT, NIGHT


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


@pytest.mark.parametrize(
    ("window_width", "window_height"), [(1000, 800), (640, 800), (640, 480)]
)
def test_nothing_in_the_panel_is_painted_over_its_neighbour(
    tmp_path, ui, window_width, window_height
):
    """Every label and every control fits in the space the layout gave it.

    The panel is lettered in the diary's own hand, so a label is as wide as the
    chosen hand makes it -- and nothing clips it: `Parchment` only clips while
    it is rolling shut. A row that does not fit is not truncated, it is painted
    across whatever is beside it, which is why this measures rather than reads.

    Both ends of the range a window can be dragged to, because the squeeze is
    not at either end but in between: the panel's 44% share is enough at the
    1000 the diary opens at and 110 points short of the wells at the 640
    `Main.qml` allows, so only one of the two ever caught the missing floor.

    And both axes, because the panel can be squeezed on either and the wave
    that fixed the width measured only the width: the six rows want 428 points
    down the sheet, which at the 480 `Main.qml` also allows is exactly what the
    floor leaves them -- four points of daylight, so the height is checked the
    same way the width is, and what does not fit has to roll rather than spill.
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

    rows = [i for i in _items(settings) if i.metaObject().className() == "SettingRow"]
    assert len(rows) == 6, f"expected the six settings, found {len(rows)}"

    # Half a point of slack: the layout rounds, the text engine does not.
    overflowing = []
    for row in rows:
        label, holder = row.childItems()[0], row.childItems()[1]
        control = holder.childItems()[0]
        for what, wanted, given in (
            ("the label", label.property("contentWidth"), label.property("width")),
            (
                "its control",
                control.property("implicitWidth"),
                holder.property("width"),
            ),
            (
                "its control, in height",
                control.property("implicitHeight"),
                holder.property("height"),
            ),
        ):
            if wanted > given + 0.5:
                overflowing.append(
                    f"{label.property('text')}: {what} wants {wanted:.1f}"
                    f" and was given {given:.1f}"
                )

    # The rows together, not only one at a time: a column squeezed shorter than
    # the sum of its rows used to spill past the sheet even when every row it
    # held was handed the height it asked for. It rolls now, so what has to
    # hold is that the roll reaches every row and hides the ones it cannot
    # show -- an unclipped roll paints them over the rod just the same.
    column = find(settings, lambda c: "ColumnLayout" in c.metaObject().className())
    roll = column.parentItem().parentItem()  # the contentItem, then the Flickable

    wanted = column.property("implicitHeight")

    if wanted > roll.property("contentHeight") + 0.5:
        overflowing.append(
            f"the roll carries {roll.property('contentHeight'):.1f} points of the"
            f" {wanted:.1f} the rows want, so the last of them is out of reach"
        )

    if wanted > roll.property("height") + 0.5 and not roll.property("clip"):
        overflowing.append(
            f"the six rows want {wanted:.1f} down a sheet"
            f" {roll.property('height'):.1f} tall and nothing clips them"
        )

    assert not overflowing, "; ".join(overflowing)


def test_the_longest_mode_name_stays_on_screen(tmp_path, ui):
    """The mode called Noturno is the widest thing the panel has to letter."""
    root, _ = opened(tmp_path, ui)
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    spin()

    column = find(settings, lambda c: "ColumnLayout" in c.metaObject().className())
    noturno = next(i for i in _items(settings) if i.property("text") == "Noturno")
    edge = QPointF(noturno.property("width"), 0)

    assert noturno.property("contentWidth") <= noturno.property("width") + 0.5

    # Inside the sheet, not merely inside the window: past the writing area is
    # already over the rod, which is on screen and still wrong.
    written = noturno.mapToItem(column, edge).x()
    assert written <= column.property("width") + 0.5, (
        f"the name runs to {written:.1f} on a sheet {column.property('width'):.1f} wide"
    )
    assert noturno.mapToScene(edge).x() <= root.property("width")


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
