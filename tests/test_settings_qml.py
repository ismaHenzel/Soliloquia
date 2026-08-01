"""The appearance panel: the scroll on the right-hand edge."""

from PySide6.QtCore import Q_ARG, QMetaObject
from qmltree import find, has_property, spin, until

from diario.diary_store import DiaryStore
from diario.preferences import Preferences
from diario.theme import LIGHT, NIGHT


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


def test_opening_one_panel_closes_the_other(tmp_path, ui):
    """Both cover the page-turn zones; two at once is two ways to be lost."""
    root, _ = opened(tmp_path, ui)
    settings, filters = find_settings(root), find_filters(root)

    QMetaObject.invokeMethod(filters, "toggle")
    assert until(lambda: filters.property("open") is True)

    QMetaObject.invokeMethod(settings, "toggle")
    assert until(lambda: settings.property("open") is True)
    assert filters.property("open") is False


def test_choosing_night_reaches_the_preferences(tmp_path, ui):
    root, prefs = opened(tmp_path, ui)
    settings = find_settings(root)

    QMetaObject.invokeMethod(settings, "chooseMode", Q_ARG("QVariant", NIGHT))
    assert until(lambda: prefs.mode == NIGHT)
    assert prefs.palette["paper"] == "#141414"

    QMetaObject.invokeMethod(settings, "chooseMode", Q_ARG("QVariant", LIGHT))
    assert until(lambda: prefs.mode == LIGHT)


def test_the_size_stepper_shows_the_menu_scale(tmp_path, ui):
    """The panel speaks 14; the disk keeps 38."""
    root, prefs = opened(tmp_path, ui)
    stepper = find(root, lambda child: "SizeStepper" in child.metaObject().className())

    assert stepper is not None, "the size stepper was never created"
    assert stepper.property("value") == prefs.apparentFontSize

    prefs.apparentFontSize = 20
    assert until(lambda: stepper.property("value") == 20)
    assert prefs.fontSize == 54


def _centre_colour(root):
    """The colour at the middle of the window, as the window actually grabbed.

    Not at the middle of the size a test asked for: `setGeometry` does not
    resize the window under the offscreen platform, so a fixed coordinate lands
    outside the image, and outside the image `pixelColor` returns an invalid
    colour -- which reads as black. Two black samples would make a beige page
    that never changed look exactly like one that went dark.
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
