# -*- mode: python ; coding: utf-8 -*-

import imageio_ffmpeg

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[(imageio_ffmpeg.get_ffmpeg_exe(), 'imageio_ffmpeg/binaries')],
    datas=[
        ('Data/PIData.csv', 'Data'),
        ('assets/code_logo.png', 'assets'),
        ('assets/dropdown_arrow.png', 'assets'),
        ('assets/uniper_logo.png', 'assets'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GT_App',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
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
    upx=True,
    upx_exclude=[],
    name='GT_App',
)
