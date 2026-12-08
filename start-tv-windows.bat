@echo off
rem Opens the TV page full-screen in Microsoft Edge (for a Windows mini PC behind the TV).
rem Start the server first with start-windows.bat. Press Alt+F4 to close.
start "" msedge --kiosk http://localhost:8080/tv --edge-kiosk-type=fullscreen --no-first-run
