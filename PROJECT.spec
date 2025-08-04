# -*- mode: python -*-
import json, os
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

here = os.path.abspath(os.path.dirname(__file__))

with open(os.path.join(here, 'version.json')) as vf:
    v = json.load(vf)
VERSION = f"{v['major']}.{v['minor']}.{v['patch']}"

datas = collect_data_files('samples', subdir='samples')
datas += collect_data_files('src', includes=['*.png','*.ico','*.gif'])
hiddenimports = (
    collect_submodules('playwright') +
    collect_submodules('apscheduler') +
    collect_submodules('webdriver_manager')
)
hiddenimports = [m for m in hiddenimports if m]

block_cipher = None
a = Analysis(
    ['main.py'],
    pathex=[here],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    cipher=block_cipher
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz, a.scripts,
    exclude_binaries=True,
    name='APP_NAME',
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon=os.path.join(here, 'src', 'icon.ico'),
    version='version_file.txt'
)
coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False,
    upx=True,
    name='APP_NAME'
)