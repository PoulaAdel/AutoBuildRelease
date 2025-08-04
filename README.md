# Generic Build & Release Automation Manual

This manual provides a drop-in template for automating versioning, building, signing, and releasing any future desktop application. Replace placeholders once, then tag or merge into your main branch to produce a fully packaged installer and GitHub Release.

---

## Prerequisites

  
- Windows (for local testing) and Ubuntu-based runners (for CI).  
- Python installed (3.7+).  
- NSIS installed on Windows (`makensis.exe` in `%ProgramFiles(x86)%\NSIS\`).  
- GitHub repository with Actions enabled.  
- (Optional) Code signing certificate stored in GitHub Secrets (`CERT_PATH`, `CERT_PASS`).  

---

## Recommended Project Structure

  
```
 your-project/
 ├─ .github/
 │  └─ workflows/
 │     └─ build-release.yml
 ├─ installer/
 │  ├─ installer.nsi
 │  └─ version.nsh
 ├─ src/           # your source code
 ├─ samples/       # example data or assets
 ├─ build.bat
 ├─ version.json
 ├─ version_file.txt
 ├─ PROJECT.spec
 └─ LICENSE.txt    # (or EULA as license.txt for installer)
```

---

## Configuration Files

### version.json

Defines your application version in a single place.

```json
{
  "major": 0,
  "minor": 1,
  "patch": 0
}
```

### version_file.txt

Embeds version metadata into the executable.

```
# UTF-8
CompanyName=COMPANY_NAME
FileDescription=PROJECT_DESCRIPTION
ProductName=APP_NAME
FileVersion=${major}.${minor}.${patch}
ProductVersion=${major}.${minor}.${patch}
```

### installer/version.nsh

Centralizes version and branding for NSIS.

```nsh
!define APP_NAME "APP_NAME"
!define COMPANY_NAME "COMPANY_NAME"
!define DESCRIPTION "PROJECT_DESCRIPTION"
!define VERSION "${major}.${minor}.${patch}"
!define INSTALL_DIR "$LOCALAPPDATA\${APP_NAME}"
!define PUBLISHER "${COMPANY_NAME}"
```

### installer/installer.nsi

Basic NSIS installer script with license page, shortcuts, registry entries, and logging.

```nsi
!include "MUI2.nsh"
!include "version.nsh"

Name "${APP_NAME} ${VERSION}"
OutFile "build\${APP_NAME}_Installer.exe"
InstallDir "${INSTALL_DIR}"
RequestExecutionLevel admin

!insertmacro MUI_PAGE_LICENSE "LICENSE.txt"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

Section "Install"
  SetOutPath "$INSTDIR"
  File /r "dist\${APP_NAME}\*.*"
  CreateDirectory "$SMPROGRAMS\${APP_NAME}"
  CreateShortCut "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk" "$INSTDIR\${APP_NAME}.exe"
  CreateShortCut "$DESKTOP\${APP_NAME}.lnk" "$INSTDIR\${APP_NAME}.exe"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}" "DisplayName" "${APP_NAME} ${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}" "Publisher" "${PUBLISHER}"
  WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}" "UninstallString" "$INSTDIR\uninstall.exe"
  WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}" "EstimatedSize" 100000
  SetDetailPrint both
  FileOpen $0 "$INSTDIR\install.log" w
  FileWrite $0 "Installed ${APP_NAME} ${VERSION} at $INSTDIR$\r$\n"
  FileClose $0
  WriteUninstaller "$INSTDIR\uninstall.exe"
SectionEnd

Section "Uninstall"
  Delete "$SMPROGRAMS\${APP_NAME}\${APP_NAME}.lnk"
  Delete "$DESKTOP\${APP_NAME}.lnk"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP_NAME}"
SectionEnd
```

### build.bat

Windows script to clean, build the EXE with PyInstaller, and compile the NSIS installer.

```bat
@echo off
setlocal

set APP_NAME=APP_NAME
set SPEC_FILE=%~dp0\PROJECT.spec
set NSIS_EXE="%ProgramFiles(x86)%\NSIS\makensis.exe"

cd /d "%~dp0"

if "%1"=="--clean" (
  rd /s /q build dist __pycache__ 2>nul
  echo Cleaned previous artifacts.
)

echo Building EXE with PyInstaller...
pyinstaller --noconfirm --clean --version-file version_file.txt "%SPEC_FILE%"
if errorlevel 1 exit /b 1

echo Building NSIS installer...
if exist %NSIS_EXE% (
  %NSIS_EXE% installer\installer.nsi
  if errorlevel 1 exit /b 1
) else (
  echo NSIS not found. Install NSIS and retry.
  exit /b 1
)

echo Build complete.
dir build
dir dist\%APP_NAME%

endlocal
pause
```

### PROJECT.spec

PyInstaller spec loading version.json, embedding version metadata, and auto-collecting resources.

```python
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
    name=APP_NAME,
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
    name=APP_NAME
)
```

---

## CI Pipeline: `.github/workflows/build-release.yml`

Automates version loading, building, signing, artifact upload, and GitHub Release creation.

```yaml
name: Build & Release

on:
  push:
    branches: [main]
    tags: ['v*']
  pull_request:
    branches: [main]

jobs:
  prepare:
    runs-on: ubuntu-latest
    outputs:
      version: ${{ steps.load.outputs.version }}
    steps:
      - uses: actions/checkout@v4

      - name: Load version.json
        id: load
        run: |
          version=$(jq -r '.major + "." + .minor + "." + .patch' version.json)
          echo "version=$version" >> $GITHUB_OUTPUT

      - name: Generate version files
        run: |
          mkdir -p installer
          # version.nsh
          cat > installer/version.nsh <<EOF
!define VERSION "${{ steps.load.outputs.version }}"
EOF
          # version_file.txt
          sed "s/\${major}/${{ steps.load.outputs.version%%.* }}/;s/\${minor}/${{ steps.load.outputs.version#*. }}/;s/\${patch}/${{ steps.load.outputs.version##*. }}/;s/\${major}.${{ steps.load.outputs.version#*. }}.${{ steps.load.outputs.version##*. }}/${{ steps.load.outputs.version }}/g" version_file.txt > version_temp.txt
          mv version_temp.txt version_file.txt

  build-windows:
    needs: prepare
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Tools
        run: |
          choco install nsis -y
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          playwright install --with-deps chromium msedge

      - name: Build EXE & Installer
        run: |
          pyinstaller --noconfirm --clean --version-file version_file.txt PROJECT.spec
          "C:\Program Files (x86)\NSIS\makensis.exe" installer\installer.nsi

      - name: Sign Artifacts
        env:
          CERT_PATH: ${{ secrets.CERT_PATH }}
          CERT_PASS: ${{ secrets.CERT_PASS }}
        run: |
          signtool sign /fd SHA256 /a /f "%CERT_PATH%" /p "%CERT_PASS%" dist/APP_NAME/APP_NAME.exe
          signtool sign /fd SHA256 /a /f "%CERT_PATH%" /p "%CERT_PASS%" build/APP_NAME_Installer.exe

      - name: Upload Artifacts
        uses: actions/upload-artifact@v4
        with:
          name: APP_NAME-${{ needs.prepare.outputs.version }}
          path: |
            dist/APP_NAME/
            build/APP_NAME_Installer.exe

  create-release:
    needs: build-windows
    if: startsWith(github.ref, 'refs/tags/v')
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: APP_NAME-${{ needs.prepare.outputs.version }}
          path: release_artifacts/

      - name: Create GitHub Release
        uses: softprops/action-gh-release@v1
        with:
          tag_name: ${{ github.ref_name }}
          name: APP_NAME ${{ needs.prepare.outputs.version }}
          files: |
            release_artifacts/build/APP_NAME_Installer.exe
            release_artifacts/dist/APP_NAME.zip
```

---

## Adapting to Your Project

- **Placeholders**: Replace `APP_NAME`, `COMPANY_NAME`, and `PROJECT_DESCRIPTION` in all templates.  
- **Paths**: Adjust `src`, `samples`, and file names to match your structure.  
- **Hidden Imports**: Add or remove `collect_submodules` calls in `PROJECT.spec` if you use different libraries.  
- **Code Signing**: Store your certificate path and password in GitHub Secrets.  
- **License**: Rename or update `LICENSE.txt` to your EULA file if needed.  

---

## Next Steps

1. Commit all templates into your repo.  
2. Run `build.bat --clean` locally to verify builds.  
3. Push to main or create a `vX.Y.Z` tag to trigger CI.  
4. Confirm that artifacts, signed EXE, installer, and GitHub Release appear automatically.  

With this setup, every new project requires only placeholder edits and you’ll have end-to-end automation from source to signed installer and release.