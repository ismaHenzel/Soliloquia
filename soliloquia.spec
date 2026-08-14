# PyInstaller spec — build with: uv run pyinstaller soliloquia.spec
a = Analysis(
    ["src/main.py"],
    pathex=["src"],
    binaries=[],
    datas=[
        ("src/assets", "assets"),
        ("src/qml", "qml"),
    ],
    hiddenimports=[],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="soliloquia",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="soliloquia")
