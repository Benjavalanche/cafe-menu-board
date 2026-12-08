#!/bin/sh
# Turn off the menu board services and give the screen back to the normal login.
# Your menu stays in /opt/menu-board/data (delete that folder yourself if you want it gone).
set -e
if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo:  sudo sh linux/uninstall.sh"
  exit 1
fi
systemctl disable --now menu-board-screen.service 2>/dev/null || true
systemctl disable --now menu-board.service 2>/dev/null || true
rm -f /etc/systemd/system/menu-board-screen.service /etc/systemd/system/menu-board.service
rm -f /etc/sudoers.d/menu-board /usr/local/sbin/menu-board-netctl
nmcli connection delete menuboard-setup >/dev/null 2>&1 || true
systemctl daemon-reload
systemctl enable getty@tty1.service 2>/dev/null || true
TARGET=multi-user.target
DM=""
[ -f /opt/menu-board/.before-install ] && . /opt/menu-board/.before-install
systemctl set-default "${TARGET:-multi-user.target}" >/dev/null
[ -n "$DM" ] && systemctl enable "$DM" 2>/dev/null || true
rm -f /opt/menu-board/.before-install
echo "Menu board services removed. The app files are still in /opt/menu-board."
echo "Reboot to get the normal login screen back."
