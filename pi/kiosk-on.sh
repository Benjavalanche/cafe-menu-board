#!/bin/sh
# Turn the menu kiosk ON. From the next boot, with just power and HDMI:
# the Pi logs in to the desktop by itself, the menu server starts, and the menu fills the screen.
# Pi-hole and everything else keep running. Undo with: menu-kiosk off
set -e
APP_DIR=/opt/menu-board
STATE="$APP_DIR/.kiosk-before"
if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo:  sudo sh kiosk-on.sh   (or: menu-kiosk on)"
  exit 1
fi
if [ ! -f "$APP_DIR/server.py" ] || [ ! -f "$APP_DIR/pi/kiosk.conf" ]; then
  echo "The menu board isn't installed yet. First run:  sudo sh pi/install.sh"
  exit 1
fi
. "$APP_DIR/pi/kiosk.conf"
RUN_HOME=$(getent passwd "$RUN_USER" | cut -d: -f6)
RUN_GROUP=$(id -gn "$RUN_USER")

if [ ! -x /usr/sbin/lightdm ] && [ ! -e /etc/systemd/system/display-manager.service ]; then
  echo "This Pi has no desktop installed (it looks like Raspberry Pi OS Lite)."
  echo "Kiosk mode opens the menu in the desktop's browser, so it needs the desktop version."
  exit 1
fi

# Remember how the Pi started before, once, so "menu-kiosk off" can put it back.
if [ ! -f "$STATE" ]; then
  BLANK=""
  command -v raspi-config >/dev/null && BLANK=$(raspi-config nonint get_blanking 2>/dev/null || true)
  printf 'TARGET=%s\nBLANK=%s\n' "$(systemctl get-default)" "$BLANK" > "$STATE"
fi

echo "==> Menu server: on at boot"
systemctl enable --now menu-board.service >/dev/null

echo "==> Desktop: start at boot and log in as $RUN_USER automatically"
systemctl set-default graphical.target >/dev/null
if [ -d /etc/lightdm ]; then
  mkdir -p /etc/lightdm/lightdm.conf.d
  printf '# Added by the menu board kiosk. "menu-kiosk off" removes this file.\n[Seat:*]\nautologin-user=%s\nautologin-user-timeout=0\n' \
    "$RUN_USER" > /etc/lightdm/lightdm.conf.d/60-menu-board-kiosk.conf
fi

echo "==> Screen: never go blank"
if command -v raspi-config >/dev/null; then
  raspi-config nonint do_blanking 1 >/dev/null 2>&1 || true
fi

echo "==> Menu: opens full-screen when the desktop starts"
mkdir -p "$RUN_HOME/.config/autostart"
cat > "$RUN_HOME/.config/autostart/menu-board-kiosk.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Menu board kiosk
Comment=Sunday Crumb menu, full screen. Turn off with: menu-kiosk off
Exec=/bin/sh $APP_DIR/pi/kiosk-browser.sh
X-GNOME-Autostart-enabled=true
DESK
chown -R "$RUN_USER:$RUN_GROUP" "$RUN_HOME/.config/autostart"

echo ""
echo "Kiosk is ON. Reboot to start it:  sudo reboot"
echo "From now on, power + HDMI is all it needs; the keyboard and mouse can go."
echo "To get out with a keyboard: Alt+F4 closes the menu for 30 seconds (open a terminal and run"
echo "menu-kiosk off), or from another computer: ssh $RUN_USER@<this Pi>  then  menu-kiosk off"
