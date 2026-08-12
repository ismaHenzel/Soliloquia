"""`core/` is the diary without Qt, and that has to be checkable.

Without this test the layer is only an understanding, and understandings
slip: before this split, `preferences.py` imported `diary_store.py` purely to
find a file path. A PySide6 import in `core/` breaks nothing on the day it
lands -- it breaks months later, when someone tries to test a pure rule and
finds they need an event loop.
"""

import ast
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[2] / "src" / "diario" / "core"


def _imported_modules(source: str) -> set[str]:
    """Every top-level module the file imports, by either of the two forms."""

    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])

    return names


def _imported_targets(source: str) -> set[str]:
    """Every module a file names, fully qualified, by any of the four forms.

    `_imported_modules` above answers "which top-level package", which is the
    right question for `core/`. This one answers "which module exactly", which
    is what a guard against one specific import needs -- and it keeps the
    `node.level == 0` check that the question depends on, since a relative
    import names something else entirely.
    """

    targets: set[str] = set()

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            targets |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            targets.add(node.module)
            targets |= {f"{node.module}.{alias.name}" for alias in node.names}

    return targets


@pytest.mark.parametrize("path", sorted(CORE.glob("*.py")), ids=lambda p: p.name)
def test_core_imports_no_qt(path):
    assert "PySide6" not in _imported_modules(path.read_text(encoding="utf-8"))


def test_core_has_files_to_check():
    """A glob that finds nothing would pass in silence, proving nothing."""

    assert len(list(CORE.glob("*.py"))) >= 7


def test_preferences_does_not_reach_into_the_store():
    """The docstring at the top of this file names this exact import as the sin
    that motivated splitting `core/` from `bridge/` -- and it survived the
    split, because both files live in `bridge/` and nothing here looked.

    `bridge/strings.py` importing `bridge/preferences.py` is a different thing
    and stays allowed: `Strings` is built from a `Preferences`, so it consumes
    the type. What is banned is reaching sideways for a path.
    """

    source = (CORE.parent / "bridge" / "preferences.py").read_text(encoding="utf-8")

    assert "diario.bridge.diary_store" not in _imported_targets(source)
