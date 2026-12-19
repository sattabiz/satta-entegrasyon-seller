# -*- mode: python ; coding: utf-8 -*-
#
# Tek spec, iki derleme (buyer'daki iki spec'in birleşimi):
#   .venv_legacy (Python 3.8, PySide2) -> dist\SattaEntegrasyonSeller_Legacy\SattaEntegrasyonSeller_Legacy.exe
#   .venv        (Python 3.10+, PySide6) -> dist\SattaEntegrasyonSeller\SattaEntegrasyonSeller.exe
# Hangisinin derleneceğini çalıştıran Python sürümü belirler (app/core/qt.py ile aynı kural).
# Çalıştırma: BuilderBatFiles\build_all_installers.bat

import os
import sys

sys.path.insert(0, SPECPATH)
from versiyon import APP_NAME  # noqa: E402

LEGACY = sys.version_info < (3, 10)
QT = "PySide2" if LEGACY else "PySide6"
OTHER_QT = "PySide6" if LEGACY else "PySide2"
NAME = APP_NAME + ("_Legacy" if LEGACY else "")

BRIDGE_DIR = os.path.join(SPECPATH, "bridge", "publish")
if not os.path.isfile(os.path.join(BRIDGE_DIR, "LogoBridge.exe")):
    raise SystemExit("bridge\\publish\\LogoBridge.exe yok. Önce BuilderBatFiles\\build_bridge.bat çalıştırın.")

a = Analysis(
    ["main.py"],
    pathex=[SPECPATH],
    binaries=[],
    datas=[
        ("App_Icons/2.png", "App_Icons"),
        ("App_Icons/exeIcon.ico", "App_Icons"),
        ("bridge/publish", "bridge/publish"),
    ],
    hiddenimports=["pyodbc", QT + ".QtCore", QT + ".QtGui", QT + ".QtWidgets"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[OTHER_QT, "tkinter"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=NAME,
    icon="App_Icons/exeIcon.ico",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=NAME,
)
