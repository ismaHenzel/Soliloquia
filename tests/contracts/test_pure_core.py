"""`core/` é o diário sem Qt, e isso precisa ser verificável.

Sem este teste a camada é um combinado, e combinados escorregam: antes desta
separação, `preferences.py` importava `diary_store.py` apenas para achar um
caminho de arquivo. Um import de PySide6 em `core/` não quebra nada no dia em
que entra -- quebra meses depois, quando alguém tenta testar uma regra pura e
descobre que precisa de um event loop.
"""

import ast
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[2] / "src" / "diario" / "core"


def _imported_modules(source: str) -> set[str]:
    """Todo módulo de topo que o arquivo importa, por qualquer das duas formas."""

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
    """Um glob que não acha nada passaria em silêncio, provando nada."""

    assert len(list(CORE.glob("*.py"))) >= 7
