# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for OpenAudio Transcriber.

IMPORTANT: Filters out PyQt6's bundled MSVCP140.dll to prevent
access-violation crashes when ctranslate2 loads its own copy.
"""

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('resources/ffmpeg/*', 'resources/ffmpeg'),
        ('ui/styles.qss', 'ui'),
        ('resources/icon.ico', 'resources'),
    ],
    hiddenimports=[
        'faster_whisper',
        'ctranslate2',
        'huggingface_hub',
        'psutil',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'numpy.distutils',
        'scipy',
        'pandas',
        'IPython',
        'notebook',
        'tkinter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# ---------------------------------------------------------------------------
# Filter out PyQt6's bundled MSVCP140.dll to avoid access-violation crashes.
# The system-installed (or ctranslate2-bundled) copy is used instead.
# ---------------------------------------------------------------------------
a.binaries = [
    b for b in a.binaries
    if not (b[0].lower() == 'msvcp140.dll'
            and 'pyqt6' in b[1].lower())
]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='OpenAudio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon='resources/icon.ico',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='OpenAudio',
)
