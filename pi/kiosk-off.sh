#!/bin/sh
# Turn the menu kiosk OFF: close the full-screen menu, stop the menu server and keep it from
# starting at boot, and put the desktop login and screen blanking back how they were.
# The app and the saved menu stay installed; "menu-kiosk on" brings it all back.
APP_DIR=/opt/menu-board
STATE="$APP_DIR/.kiosk-before"
if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo:  sudo sh kiosk-off.sh   (or: menu-kiosk off)"
  exit 1
fi
RUN_USER=pi
[ -f "$APP_DIR/pi/kiosk.conf" ] && . "$APP_DIR/pi/kiosk.conf"
RUN_HOME=$(getent passwd "$RUN_USER" | cut -d: -f6)

echo "==> Menu: no longer opens at login"
rm -f "$RUN_HOME/.config/autostart/menu-board-kiosk.desktop"
pkill -f "$APP_DIR/pi/kiosk-browser.sh" 2>/dev/null || true
pkill -f "menu-board-browser" 2>/dev/null || true

echo "==> Menu server: stopped, and off at boot"
systemctl disable --now menu-board.service >/dev/null 2>&1 || true

echo "==> Desktop login and screen blanking: back to how they were"
rm -f /etc/lightdm/lightdm.conf.d/60-menu-board-kiosk.conf
if [ -f "$STATE" ]; then
  TARGET=""; BLANK=""
  . "$STATE"
  [ -n "$TARGET" ] && systemctl set-default "$TARGET" >/dev/null 2>&1 || true
  if [ -n "$BLANK" ] && command -v raspi-config >/dev/null; then
    raspi-config nonint do_blanking "$BLANK" >/dev/null 2>&1 || true
  fi
  rm -f "$STATE"
fi

echo ""
echo "Kiosk is OFF. The menu isn't using any memory now and won't start at boot."
echo "Your menu and settings are kept. Turn it back on any time with:  menu-kiosk on"
