"""The qmldir is the module's index, and an incomplete index does not complain.

A .qml that is not declared there simply does not exist as far as `import
Diario` is concerned -- no warning, no load error, until someone uses the
type. And a declared path that is not on disk fails only when that screen
opens.
"""

from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[2] / "src" / "diario" / "qml" / "Diario"
QMLDIR = MODULE / "qmldir"


def _declared() -> dict[str, str]:
    """Type name -> declared path, for every type line in the qmldir."""

    declarations = {}
    for raw in QMLDIR.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "module ", "typeinfo ", "depends ")):
            continue
        parts = line.removeprefix("singleton ").split()
        declarations[parts[0]] = parts[2]

    return declarations


def test_every_qml_file_is_declared():
    on_disk = {str(p.relative_to(MODULE)) for p in MODULE.rglob("*.qml")}

    assert on_disk - set(_declared().values()) == set()


def test_every_declaration_exists_on_disk():
    missing = {path for path in _declared().values() if not (MODULE / path).exists()}

    assert missing == set()


def test_the_type_name_matches_the_file_name():
    """`Parchment 1.0 shared/Roller.qml` would load the wrong component."""

    for name, path in _declared().items():
        assert Path(path).stem == name


@pytest.mark.parametrize("required", ["module Diario", "typeinfo", "depends QtQuick"])
def test_the_module_header_is_intact(required):
    assert required in QMLDIR.read_text(encoding="utf-8")
