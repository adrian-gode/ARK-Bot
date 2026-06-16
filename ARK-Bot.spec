# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller-Spec für den ARK Discord Bot (Onefile-Exe inkl. Tesseract).

Bauen:  pyinstaller ARK-Bot.spec --noconfirm
Ergebnis: dist/ARK-Bot.exe
"""

from PyInstaller.building.datastruct import Tree

# Pfad zur Tesseract-Installation – bei Bedarf anpassen
TESSERACT_DIR = r"C:\Program Files\Tesseract-OCR"

# Gesamtes Tesseract-Verzeichnis ins Bundle (Unterordner "tesseract")
tess_tree = Tree(TESSERACT_DIR, prefix="tesseract")


a = Analysis(
    ["src/main.py"],
    pathex=["."],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    tess_tree,
    [],
    name="ARK-Bot",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,          # GUI-App: kein Konsolenfenster
    disable_windowed_traceback=False,
    icon=None,
)
