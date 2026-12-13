from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
SRC_DIR = ROOT / "src"
UI_DIST = SRC_DIR / "stratadb" / "ui_dist"

if not UI_DIST.exists():
    raise SystemExit(
        f"Compiled frontend not found at {UI_DIST}. "
        "Run 'npm run build' inside the frontend/ directory first."
    )

hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "pymysql",
    "cryptography",
    "webview",
    "stratadb.server",
    "stratadb.desktop",
    "stratadb.engines.mysql_engine",
]

a = Analysis(
    [str(ROOT / "build" / "launch_desktop.py")],
    pathex=[str(SRC_DIR)],
    binaries=[],
    datas=[(str(UI_DIST), "stratadb/ui_dist")],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Strata",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    # Uncomment once you place a 256x256 icon at installer/strata.ico:
    # icon=str(ROOT / "installer" / "strata.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Strata",
)