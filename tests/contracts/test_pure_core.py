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


@pytest.mark.parametrize("path", sorted(CORE.glob("*.py")), ids=lambda p: p.name)
def test_core_imports_no_qt(path):
    assert "PySide6" not in _imported_modules(path.read_text(encoding="utf-8"))


def test_core_has_files_to_check():
    """A glob that finds nothing would pass in silence, proving nothing."""

    assert len(list(CORE.glob("*.py"))) >= 7
