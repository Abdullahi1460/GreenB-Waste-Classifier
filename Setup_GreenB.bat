@echo off
title GreenB App Installer
color 0a

echo ====================================================
echo       GREENB SORTING MACHINE - SETUP WIZARD
echo ====================================================
echo.

:: Check for python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python was not found!
    echo Please download Python from python.org, install it,
    echo and ensure you check the box that says:
    echo "Add python.exe to PATH" at the bottom of the installer.
    echo.
    pause
    exit /b
)

echo [1/3] Python detected successfully.
echo.
echo [2/3] Installing all required AI and Camera modules...
echo This might take a few minutes if downloading for the first time.
python install_requirements.py

echo.
echo [3/3] Placing the GreenB App shortcut on your Desktop...
powershell -Command "$WshShell = New-Object -comObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\GreenB.lnk'); $Shortcut.TargetPath = 'pythonw.exe'; $Shortcut.Arguments = 'waste_app_gui.py'; $Shortcut.WorkingDirectory = '%CD%'; $Shortcut.IconLocation = '%CD%\logo.ico'; $Shortcut.Save()"

echo.
echo ====================================================
echo    SUCCESS! GreenB App is now installed.
echo    You can now close this window and double click 
echo    the GreenB logo on your Desktop!
echo ====================================================
pause
