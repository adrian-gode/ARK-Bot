@echo off
REM Baut die ARK-Bot.exe (inkl. gebündeltem Tesseract)
echo === Installiere PyInstaller (falls noetig) ===
pip install pyinstaller

echo.
echo === Baue Exe ===
pyinstaller ARK-Bot.spec --noconfirm

echo.
echo Fertig! Die Exe liegt unter:  dist\ARK-Bot.exe
pause
