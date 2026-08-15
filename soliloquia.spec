# PyInstaller spec -- build with: uv run pyinstaller soliloquia.spec
#
# PySide6 ships the whole of Qt, and PyInstaller's hook collects nearly all of
# it whether or not anything imports it. Left alone that is a 550 MB folder,
# 195 MB of which is libQt6WebEngineCore -- a browser engine this diary never
# opens. The two lists below drop what the app demonstrably does not touch.
#
# Adding a Qt module to the app means taking its name OUT of these lists. The
# symptom of forgetting is not a build error: it is a window that never
# appears, or a QML import that fails at runtime on the packaged copy only.

# Shared libraries, by filename prefix.
UNUSED_LIBRARIES = (
    "libQt6WebEngine",
    "libQt6WebChannel",  # only ever used to talk to WebEngine
    "libQt6WebSockets",
    "libQt6Pdf",
    "libQt63D",
    "libQt6Quick3D",
    "libQt6Charts",
    "libQt6DataVisualization",
    "libQt6Multimedia",
    "libQt6Designer",
    "libQt6Help",
    "libQt6Sql",
    "libQt6Test",
    "libQt6Bluetooth",
    "libQt6Nfc",
    "libQt6SerialPort",
    "libQt6Location",
    "libQt6Positioning",
    "libQt6Sensors",
)

# QML modules, by the folder they arrive in.
UNUSED_QML_MODULES = (
    "QtWebEngine",
    "QtWebChannel",
    "QtWebSockets",
    "Qt3D",
    "QtQuick3D",
    "QtCharts",
    "QtDataVisualization",
    "QtMultimedia",
    "QtPositioning",
    "QtLocation",
    "QtSensors",
    "QtTest",
    "QtPdf",
)


def keeps(destination):
    """Whether a file PyInstaller collected belongs in the bundle."""

    name = destination.replace("\\", "/")
    leaf = name.rsplit("/", 1)[-1]

    if leaf.startswith(UNUSED_LIBRARIES):
        return False

    return not any(f"Qt/qml/{module}" in name for module in UNUSED_QML_MODULES)


a = Analysis(
    ["src/main.py"],
    pathex=["src"],
    binaries=[],
    datas=[
        ("src/assets", "assets"),
        ("src/qml", "qml"),
    ],
    hiddenimports=[],
    excludes=[
        "tkinter",
        # Bundled otherwise because `grip` (a README previewer, and a dev-only
        # tool) drags Flask in behind it.
        "flask",
        "jinja2",
        "werkzeug",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebEngineQuick",
        "PySide6.QtMultimedia",
        "PySide6.QtCharts",
        "PySide6.QtDataVisualization",
        "PySide6.Qt3DCore",
        "PySide6.QtQuick3D",
        "PySide6.QtSql",
        "PySide6.QtTest",
        "PySide6.QtBluetooth",
        "PySide6.QtPositioning",
        "PySide6.QtLocation",
    ],
)

a.binaries = [entry for entry in a.binaries if keeps(entry[0])]
a.datas = [entry for entry in a.datas if keeps(entry[0])]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="soliloquia",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="soliloquia")
