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