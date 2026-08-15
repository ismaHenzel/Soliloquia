"""What leaves the machine when a release is cut.

None of this is exercised by running the app, which is exactly the problem:
the launcher entry and the icon are read by the desktop environment weeks
after the build, on someone else's computer, where a mistake shows up as a
menu item with a blank square and no error anywhere.

The entry is generated rather than committed as a finished file because its
`Comment` is screen text, and screen text in this project lives in
`core/strings.py` in all three languages. A hand-written `.desktop` would be
the one place a phrase could be added in English alone.
"""

import ast
import configparser
import struct
from pathlib import Path

import pytest

from core.strings import LANGUAGES, text_for
from tools.desktop_entry import EXEC_PLACEHOLDER, ICON_SIZE, WM_CLASS, desktop_entry

ROOT = Path(__file__).resolve().parents[2]
ICON = ROOT / "src" / "assets" / "icon.png"
INSTALLER = ROOT / "tools" / "install.sh"


def _parsed():
    """The generated entry, read the way a desktop environment reads it."""

    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str  # `Comment[pt]` is not `comment[pt]`
    parser.read_string(desktop_entry())

    return parser["Desktop Entry"]


def _png_size(path: Path) -> tuple[int, int]:
    """The pixel width and height out of a PNG's IHDR chunk."""

    header = path.read_bytes()[:24]
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")

    return struct.unpack(">II", header[16:24])


def test_the_entry_parses_as_a_desktop_file():
    """A desktop environment silently ignores an entry it cannot parse: no
    dialog, no log, just an app that never appears in the menu."""

    assert _parsed()["Type"] == "Application"


def test_every_language_describes_the_app_in_the_launcher():
    """The reason the entry is generated at all.

    This goes red the day a fourth language is added to `LANGUAGES` without
    the launcher following it -- the failure mode a committed `.desktop` file
    could never report.
    """

    entry = _parsed()

    for language in LANGUAGES:
        comment = text_for(language["id"])["launcherComment"]
        key = "Comment" if language["id"] == "en" else f"Comment[{language['id']}]"

        assert entry[key] == comment


def test_the_languages_are_worth_checking():
    """Were `LANGUAGES` ever empty, the loop above would assert nothing at all
    and stay green -- the failure this project has hit twice before."""

    assert len(LANGUAGES) >= 3


def test_the_icon_is_named_rather_than_pathed():
    """`Icon=soliloquia` lets the theme pick the size it wants for the panel,
    the menu and the alt-tab switcher. An absolute path pins all three to one
    file and breaks the moment the folder moves."""

    icon = _parsed()["Icon"]

    assert "/" not in icon
    assert not icon.endswith(".png")


def test_the_exec_line_is_a_placeholder_for_the_installer():
    """The binary's path is only known on the machine that extracts the
    tarball, so the shipped entry cannot carry a real one."""

    assert _parsed()["Exec"] == EXEC_PLACEHOLDER


def test_the_installer_replaces_the_placeholder_it_is_given():
    """Two files have to agree on the same token. Nothing but this test
    notices when one of them changes it."""

    assert EXEC_PLACEHOLDER in INSTALLER.read_text(encoding="utf-8")


def test_the_window_class_lets_the_running_app_find_its_entry():
    """Without this the app runs with a generic icon even when the entry is
    installed correctly: the compositor never connects window to launcher."""

    assert _parsed()["StartupWMClass"] == WM_CLASS


def test_the_app_announces_the_same_desktop_file_name():
    """`StartupWMClass` covers X11; Wayland matches on the name the app itself
    reports through `setDesktopFileName`. Both have to name the same entry."""

    source = (ROOT / "src" / "main.py").read_text(encoding="utf-8")

    assert f'setDesktopFileName("{WM_CLASS}")' in source


def _main_body_source() -> list[str]:
    """Every statement of `main()`, in order, one string each."""

    tree = ast.parse((ROOT / "src" / "main.py").read_text(encoding="utf-8"))
    body = next(
        node.body
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "main"
    )

    return [ast.unparse(statement) for statement in body]


def test_the_window_icon_is_set_only_once_the_app_exists():
    """A `QIcon` cannot be built before the `QApplication` is: Qt aborts the
    process with "Must construct a QGuiApplication before a QPixmap".

    Nothing else in the suite sees this. The tests drive the QML through their
    own `QApplication` from `conftest.py` and never call `main()`, so the
    packaged app was the first thing to run this order -- and it dumped core
    on launch, which a passing suite had said nothing about.
    """

    statements = _main_body_source()
    constructs_app = next(
        index
        for index, line in enumerate(statements)
        if "QApplication(sys.argv)" in line
    )
    sets_icon = next(
        index for index, line in enumerate(statements) if "setWindowIcon" in line
    )

    assert sets_icon > constructs_app


@pytest.mark.parametrize("key", ["Name", "Comment", "Exec", "Icon"])
def test_no_value_runs_past_the_end_of_its_line(key):
    """`.desktop` is a line-based format with no escaping for newlines: one
    embedded in a translated comment truncates the entry at that point and
    takes every key below it with it."""

    assert "\n" not in _parsed()[key]


def test_the_icon_ships_with_the_app():
    """PyInstaller copies `src/assets` wholesale, so the icon is in the bundle
    for free -- but only while it is in that folder."""

    assert ICON.is_file()


def test_the_icon_is_the_size_the_installer_files_it_under():
    """The installer writes into `hicolor/<size>/apps/`, and a theme trusts
    that folder name over the file. An icon filed under the wrong size is
    rescaled twice and comes out soft."""

    assert _png_size(ICON) == (ICON_SIZE, ICON_SIZE)


def test_the_installer_files_the_icon_under_that_same_size():
    """The shell script cannot import the constant, so it repeats it -- and a
    repeated constant is one someone will change in only one of the two
    places."""

    installer = INSTALLER.read_text(encoding="utf-8")

    assert "hicolor" in installer
    assert f"{ICON_SIZE}x{ICON_SIZE}" in installer
