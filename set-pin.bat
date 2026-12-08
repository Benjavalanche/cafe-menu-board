@echo off
cd /d "%~dp0"
title Menu board PIN
echo Set the PIN the phone asks for before prices or items can change.
echo Leave it blank and press Enter to turn the PIN off.
echo.
set "NEWPIN="
set /p NEWPIN=New PIN (4 to 8 digits): 
where py >nul 2>nul
if %errorlevel%==0 (set "PY=py") else (set "PY=python")
if "%NEWPIN%"=="" (%PY% server.py --clear-pin) else (%PY% server.py --set-pin %NEWPIN%)
echo.
pause
