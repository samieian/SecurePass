@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher was not found. Install Python first.
  pause
  exit /b 1
)
py -m pip install --upgrade pyinstaller pillow customtkinter==5.2.2
if errorlevel 1 (
  echo Failed to install PyInstaller.
  pause
  exit /b 1
)
py make_icon.py
if errorlevel 1 exit /b 1
py -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all customtkinter --add-data "SecurePass.ico;." --icon SecurePass.ico --name SecurePass app.py
if errorlevel 1 (
  echo Build failed.
  pause
  exit /b 1
)
echo Build finished: dist\SecurePass.exe
explorer "dist"
pause
