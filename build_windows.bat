@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --onedir --name OmniLnk --icon assets/omnilnk.ico --add-data "assets;assets" main.py || exit /b 1
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" (echo Install Inno Setup 6 first. & exit /b 1)
"%ISCC%" installer\OmniLnk.iss || exit /b 1
echo Installer ready: release\OmniLnk_Setup.exe
