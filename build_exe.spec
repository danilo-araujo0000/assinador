# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

# Análise do aplicativo principal
a_main = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('config.json', '.'),
        ('monitormanager/*.xml', 'monitormanager'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz_main = PYZ(a_main.pure, a_main.zipped_data, cipher=block_cipher)

exe_main = EXE(
    pyz_main,
    a_main.scripts,
    [],
    exclude_binaries=True,
    name='AssinadorPDF',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Sem console para o app principal
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

# Análise do utilitário de monitor
a_util = Analysis(
    ['monitor_util.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('monitormanager/*.xml', 'monitormanager'),
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz_util = PYZ(a_util.pure, a_util.zipped_data, cipher=block_cipher)

exe_util = EXE(
    pyz_util,
    a_util.scripts,
    [],
    exclude_binaries=True,
    name='MonitorUtil',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,  # Com console para o utilitário
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

# Coletar todos os arquivos
coll = COLLECT(
    exe_main,
    a_main.binaries,
    a_main.zipfiles,
    a_main.datas,
    exe_util,
    a_util.binaries,
    a_util.zipfiles,
    a_util.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AssinadorPDF',
)
