MENU BOARD ON A RASPBERRY PI THAT ALSO RUNS OTHER THINGS (PI-HOLE AND SO ON)
============================================================================

This setup keeps your Raspbian desktop and everything on it. Installing only copies the
menu app to /opt/menu-board. Nothing starts at boot until you turn the kiosk on, and
turning it off puts the Pi back the way it was.

Works on Raspbian / Raspberry Pi OS Buster (2019) or newer, with the desktop.

ONE TIME: INSTALL (with keyboard and mouse)
1. Copy menu-board-2.5.3-pi.zip to a USB stick and plug the stick into the Pi.
   The stick shows up on the desktop. Copy the zip to the Pi's home folder.
2. Open a Terminal and type:
       cd ~
       unzip menu-board-2.5.3-pi.zip
       cd menu-board
       sudo sh pi/install.sh
   It installs Chromium or Python only if they are missing, and picks a free port
   (8080, or the next free one if Pi-hole or something else already uses it).

THREE WAYS TO RUN IT
   OFF     Nothing runs. This is how it starts after installing.
   MANUAL  menu-kiosk start / menu-kiosk stop
           Runs just this time. Nothing changes at boot, so a reboot leaves it off.
   KIOSK   menu-kiosk on / menu-kiosk off
           Starts by itself at every boot, full screen, with only power and HDMI.
   menu-kiosk status tells you which one is active.

RUN IT MANUALLY (just this time)
       menu-kiosk start
   The terminal shows the phone address and a QR code. Scan it, then press Enter and the
   menu opens full screen (Alt+F4 closes it). To stop everything:
       menu-kiosk stop

TURN KIOSK MODE ON (every boot)
       menu-kiosk on
       sudo reboot
   From then on the Pi needs only power and HDMI. It logs in to the desktop by itself,
   starts the menu server and shows the menu full screen. Pi-hole keeps running.
   The first time, the TV shows a QR code for the phone controls. The starting PIN is 2468.

TURN KIOSK MODE OFF
       menu-kiosk off
   This closes the menu, stops the menu server so it uses no memory, keeps it from
   starting at boot, and puts the desktop login and screen blanking back how they were.
   Your menu and settings are kept for next time.
   With the menu on screen, use either:
     - Keyboard: press Alt+F4. The menu closes for 30 seconds. Press Ctrl+Alt+T for a
       Terminal and type menu-kiosk off.
     - Another computer: ssh pi@<the Pi's address>, then menu-kiosk off.

CHECK IT (AND GET THE PHONE QR CODE)
       menu-kiosk status
   Shows whether the kiosk is on, whether the server is running, the phone and TV
   addresses, and a QR code to scan with the phone.

UPDATE TO A NEWER VERSION
   Unzip the new version and run sudo sh pi/install.sh again. The saved menu is kept,
   and if the kiosk is on it stays on.

REMOVE COMPLETELY (this also deletes the saved menu)
       menu-kiosk uninstall

Without kiosk mode you can also try it by hand: cd ~/menu-board, then sh start-linux.sh,
and open http://localhost:8080/tv in the browser.

Note: the pi/ scripts skip the Wi-Fi setup screens from the linux/ installer on purpose,
so the menu never touches the network settings Pi-hole relies on.
