# -*- mode: python ; coding: utf-8 -*-

import sys
import os

block_cipher = None

spec_dir = os.path.abspath(SPECPATH)

datas = [
    (os.path.join(spec_dir, 'data', 'piece_templates'), os.path.join('data', 'piece_templates')),
    (os.path.join(spec_dir, 'stockfish', 'stockfish-windows-x86-64-avx2.exe'), 'stockfish'),
]

binaries = []

hiddenimports = [
    'PyQt6',
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'cv2',
    'numpy',
    'chess',
    'stockfish',
    'PIL',
    'mss',
    'pyautogui',
]

a = Analysis(
    [os.path.join(spec_dir, 'src', 'main.py')],
    pathex=[os.path.join(spec_dir, 'src')],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AI-Chess-Assistant',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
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
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AI-Chess-Assistant',
)
