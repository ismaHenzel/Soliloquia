#!/usr/bin/env python3
"""Builds the launcher entry the Linux tarball ships.

The entry is generated rather than kept as a finished file for one reason:
its `Comment` is text a person reads on screen, in the application menu, and
every such phrase in this project lives in `core/strings.py` in all three
languages at once. A hand-written `.desktop` would be the single place where
a phrase could be added in English alone and nothing would notice.

`Exec` cannot be written here -- the path only exists on the machine that
extracts the tarball -- so it leaves a placeholder for `tools/install.sh` to
fill in. `tests/contracts/test_packaging.py` holds the two files to the same
token.

Run to print the entry:

    uv run python tools/desktop_entry.py
"""

from __future__ import annotations

import sys
from typing import Final

from core.strings import DEFAULT_LANGUAGE, LANGUAGES, text_for

# What `tools/install.sh` swaps for the absolute path of the binary.
EXEC_PLACEHOLDER: Final = "@EXEC@"

# The one square the icon ships at. `install.sh` files it under the matching
# `hicolor/<size>/apps/` folder, and a theme trusts that folder over the file.
ICON_SIZE: Final = 512

# Three things have to agree on this name for the running window to wear the
# launcher's icon: the entry's filename, its `StartupWMClass` (which is what
# X11 matches on) and the name the app reports through `setDesktopFileName`
# (which is what Wayland matches on).
WM_CLASS: Final = "soliloquia"

APP_NAME: Final = "Soliloquia"

# `Office` is the main category a diary belongs to, and `TextEditor` is the
# additional one that puts it beside the editors rather than the spreadsheets.
#
# Exactly one main category, deliberately. `desktop-file-validate` hints that
# `TextEditor` is usually paired with `Utility`, but `Utility` is itself a
# main category, and two of those make the menu list the diary twice. The
# advisory hint is the lesser problem, so it stays unfixed.
CATEGORIES: Final = ("Office", "TextEditor")


def _comment_lines() -> list[str]:
    """One `Comment` per language, the default one unsuffixed.

    A desktop environment falls back to the bare `Comment` when it has no
    entry for the user's locale, so that one carries `DEFAULT_LANGUAGE` and
    the others carry their own suffix.
    """

    lines = []
    for language in LANGUAGES:
        code = language["id"]
        suffix = "" if code == DEFAULT_LANGUAGE else f"[{code}]"
        lines.append(f"Comment{suffix}={text_for(code)['launcherComment']}")

    return lines


def desktop_entry() -> str:
    """The full `.desktop` file, with `Exec` still a placeholder."""

    header = [
        "[Desktop Entry]",
        # The version of the spec the file follows, not the app's own.
        "Version=1.0",
        "Type=Application",
        f"Name={APP_NAME}",
    ]
    body = [
        f"Exec={EXEC_PLACEHOLDER}",
        # A bare name, not a path: it lets the theme pick the size it wants
        # for the panel, the menu and the switcher independently.
        f"Icon={WM_CLASS}",
        "Terminal=false",
        f"Categories={';'.join(CATEGORIES)};",
        f"StartupWMClass={WM_CLASS}",
    ]

    return "\n".join([*header, *_comment_lines(), *body]) + "\n"


if __name__ == "__main__":
    sys.stdout.write(desktop_entry())
