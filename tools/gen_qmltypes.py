#!/usr/bin/env python3
"""Regenerates the type description qmllint needs for the `Diario` module.

The QML side reaches DiaryStore, Preferences, Strings, HighlightMarker and
ChapterFormatter through `import Diario`, but those types only come into
existence when Python imports
the modules that carry the @QmlElement decorators. qmllint reads files, not a
running interpreter, so without this it cannot resolve any of them and every
`DiaryStore.currentDate` in the project comes back as "Unqualified access".

Run this after changing any Property, Signal or Slot exposed to QML:

    .venv/bin/python tools/gen_qmltypes.py

Then `pyside6-qmllint -I tools/qmltypes -I src/diario/qml src/diario/qml/*.qml`
type-checks the QML against the real Python API.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from diario.qmlmodule import (
    QML_IMPORT_MAJOR_VERSION,
    QML_IMPORT_MINOR_VERSION,
    QML_IMPORT_NAME,
)

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "src" / "diario"
SOURCES = [
    PACKAGE / "diary_store.py",
    PACKAGE / "preferences.py",
    PACKAGE / "strings_qml.py",
    PACKAGE / "highlight_marker.py",
    PACKAGE / "chapter_format.py",
]
OUT_DIR = ROOT / "tools" / "qmltypes" / QML_IMPORT_NAME
QMLTYPES = OUT_DIR / "diario.qmltypes"


class GenerationError(Exception):
    """A step failed; the message is what the underlying tool said."""


def _tool(name: str) -> str:
    """Prefers the tools next to the interpreter running this script."""

    candidate = Path(sys.executable).parent / name

    return str(candidate) if candidate.exists() else name


def _run(*command: str) -> str:
    """Run `command` and return its stdout, or raise with its stderr."""

    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise GenerationError(result.stderr)

    return result.stdout


def dump_metaobjects() -> str:
    """The raw metaobject JSON for every QML-exposed source file."""

    return _run(_tool("pyside6-metaobjectdump"), *(str(s) for s in SOURCES))


def as_objects(dump: str) -> str:
    """The same dump with every @QmlElement class marked as a QObject.

    metaobjectdump decides that flag by matching the base class name against a
    hardcoded list -- QObject, QQuickItem, QQuickPaintedItem and the item
    models. It never imports anything, so a class deriving from any other
    QObject subclass (ChapterFormatter's QSyntaxHighlighter) is reported as a
    plain record and qmltyperegistrar then drops it from the .qmltypes without
    failing. Carrying QML.Element is proof enough that it is a QObject.
    """

    data = json.loads(dump)
    for entry in data:
        for cls in entry.get("classes", []):
            if _is_qml_element(cls):
                cls["object"] = True

    return json.dumps(data)


def _is_qml_element(cls: dict) -> bool:
    """Whether the class carries the QML.Element marker @QmlElement adds."""

    return any(
        info.get("name") == "QML.Element" for info in cls.get("classInfos") or []
    )


def exposed_classes(dump: str) -> list[str]:
    """The names of the classes the dump found that QML will actually see.

    The sources also define plain records (`Page`, `UnderlineSegment`, ...) which
    metaobjectdump reports and qmltyperegistrar then ignores; counting those
    would make the "nothing to write" check below pass on an empty module.
    """

    return [
        cls["className"]
        for entry in json.loads(dump)
        for cls in entry.get("classes", [])
        if _is_qml_element(cls)
    ]


def write_qmltypes(dump: str) -> None:
    """Turn the metaobject dump into the .qmltypes file qmllint reads.

    Qt's own metatypes are not shipped with the PySide6 wheel, so the QObject
    and QQuickPaintedItem base classes are always reported as missing. The
    generated file is still complete for our own properties and methods.
    """

    with tempfile.TemporaryDirectory() as tmp:
        metaobjects = Path(tmp) / "metaobjects.json"
        metaobjects.write_text(dump, encoding="utf-8")

        _run(
            _tool("pyside6-qmltyperegistrar"),
            f"--import-name={QML_IMPORT_NAME}",
            f"--major-version={QML_IMPORT_MAJOR_VERSION}",
            f"--minor-version={QML_IMPORT_MINOR_VERSION}",
            f"--generate-qmltypes={QMLTYPES}",
            "-o",
            str(Path(tmp) / "registration.cpp"),
            str(metaobjects),
        )


def write_qmldir() -> None:
    """`depends QtQuick` is what lets qmllint resolve HighlightMarker's
    QQuickPaintedItem base class, which lives in QtQuick's own qmltypes."""

    (OUT_DIR / "qmldir").write_text(
        f"module {QML_IMPORT_NAME}\ntypeinfo {QMLTYPES.name}\ndepends QtQuick\n",
        encoding="utf-8",
    )


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    try:
        dump = as_objects(dump_metaobjects())
        classes = exposed_classes(dump)

        # metaobjectdump chokes on bare relative imports (`from . import x`),
        # so a silent empty dump means a source file needs an absolute import.
        if not classes:
            raise GenerationError("no QML-exposed classes found -- nothing to write\n")

        write_qmltypes(dump)
        write_qmldir()
    except GenerationError as exc:
        sys.stderr.write(str(exc))
        return 1

    print(f"wrote {QMLTYPES.relative_to(ROOT)} ({', '.join(classes)})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
