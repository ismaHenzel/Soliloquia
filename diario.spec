# PyInstaller spec — build with: uv run pyinstaller diario.spec
a = Analysis(
    ["src/diario/main.py"],
    pathex=["src"],
    binaries=[],
    datas=[
        ("src/diario/assets", "assets"),
        ("src/diario/qml", "qml"),
    ],
    hiddenimports=[],
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="diario-antigo",
    console=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="diario-antigo")
