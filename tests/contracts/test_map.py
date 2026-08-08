"""The screen map in docs/ is a second index of the tree, and it rots in silence.

`docs/mapa.html` answers "this broke on screen -- which file draws it?", which
only works while it agrees with the tree. Nothing about a moved component makes
the map complain: the page still renders, still looks authoritative, and sends
the reader to a path that stopped existing. It is the same failure the qmldir
has, so it gets the same guard, in both directions -- every file on disk is
named in the map, and every path the map names is on disk.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "docs" / "mapa.html"
MODULE = ROOT / "src" / "diario" / "qml" / "Diario"
PACKAGE = ROOT / "src" / "diario"

TEXT = MAP.read_text(encoding="utf-8")

QML_ON_DISK = sorted(p.relative_to(MODULE).as_posix() for p in MODULE.rglob("*.qml"))
MODULES_ON_DISK = sorted(
    p.relative_to(PACKAGE).as_posix()
    for folder in ("bridge", "core")
    for p in (PACKAGE / folder).glob("*.py")
    if p.name != "__init__.py"
)


@pytest.mark.parametrize("qml", QML_ON_DISK)
def test_every_qml_file_is_on_the_map(qml):
    """A component nobody mapped is a component the reader cannot find."""

    assert qml in TEXT


@pytest.mark.parametrize("module", MODULES_ON_DISK)
def test_every_bridge_and_core_module_is_on_the_map(module):
    assert module in TEXT


def test_every_qml_path_the_map_names_exists():
    """The other direction: a path left behind by a move still reads as true."""

    named = set(re.findall(r"(?:shared|pages)/[\w/]+\.qml", TEXT))
    missing = {path for path in named if not (MODULE / path).exists()}

    assert missing == set()


def test_every_module_path_the_map_names_exists():
    named = set(re.findall(r"(?:bridge|core)/\w+\.py", TEXT))
    missing = {path for path in named if not (PACKAGE / path).exists()}

    assert missing == set()


def test_the_map_has_something_to_check():
    """Globs that find nothing would pass in silence, proving nothing."""

    assert len(QML_ON_DISK) >= 22
    assert len(MODULES_ON_DISK) >= 12
