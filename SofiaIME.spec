# -*- mode: python ; coding: utf-8 -*-
# 📌 PyInstaller設定（単体exe）

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/sofiaime.ico', 'assets'), ('assets/sofiaime.png', 'assets'),
           ('data/kaomoji.json', 'data'), ('data/emoji.json', 'data'),
           ('data/dictionary.json', 'data')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SofiaIME',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/sofiaime.ico',
    version='version_info.txt',
)
