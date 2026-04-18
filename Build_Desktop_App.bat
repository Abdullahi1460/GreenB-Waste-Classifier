@echo off
title GreenB App Compiler (PyInstaller)
color 0b

echo =========================================================
echo       GREENB - DESKTOP EXECUTABLE COMPILER (.EXE)
echo =========================================================
echo.
echo This process will compile your Python script, AI models, 
echo and graphic interface into a standalone "GreenB_App.exe"
echo so you do NOT need Python to run it.
echo.
echo Please note: Because Artificial Intelligence (PyTorch) is 
echo extremely heavy, the final application folder will be 
echo roughly 1.5GB - 2GB in size.
echo.
echo WARNING: This process may take 15-30 minutes to complete.
echo Please do not close this window!
echo.
pause

echo.
echo [1/3] Installing PyInstaller...
python -m pip install pyinstaller

echo.
echo [2/3] Compiling App... this will take a long time...
:: --onedir is used instead of --onefile so the app launches instantly. 
:: --onefile with AI models takes 3 minutes to extract to temp on every click!
pyinstaller --noconfirm --onedir --windowed --icon "logo.ico" --name "GreenB_App" --add-data "logo.png;." --add-data "models;models/" --collect-all customtkinter --collect-all ultralytics "waste_app_gui.py"

echo.
echo [3/3] Build Complete!
echo.
echo =========================================================
echo SUCCESS! 
echo Your fully standalone Desktop App has been built.
echo.
echo Go to the new "dist" folder inside your project.
echo Inside "dist\GreenB_App", you will find "GreenB_App.exe".
echo You can right click this .exe and "Send to -> Desktop (Shortcut)"
echo or you can zip the entire "GreenB_App" folder to send to someone else!
echo =========================================================
pause
