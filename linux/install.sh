#!/bin/sh
# Menu board installer for Debian-family Linux: Armbian, DietPi, Raspberry Pi OS,
# Debian, Ubuntu. Works on Orange Pi, Raspberry Pi, Radxa and other boards, or a PC.
#
# What it does:
#   1. Installs Python 3, Chromium and the small "cage" kiosk window manager (no desktop needed).
#   2. Copies the app to /opt/menu-board (your saved menu is kept if it's already there).
#   3. Starts the menu server at boot.
#   4. Shows the TV page full-screen on the HDMI screen at boot.
#
#   5. Lets the board set up its own Wi-Fi from the TV + a phone (needs NetworkManager).
#   6. Turns on automatic security updates and keeps logs small to protect the SD card.
#
# Run from inside the unzipped menu-board folder:
#   sudo sh linux/install.sh                 (TV screen + server, the normal setup)
#   sudo sh linux/install.sh --server-only   (no TV screen, e.g. a server in a closet)
#   add --yes to accept every default without questions
set -e

APP_DIR=/opt/menu-board
PORT=8080
SERVER_ONLY=0
ASK=1
for arg in "$@"; do
  case "$arg" in
    --server-only) SERVER_ONLY=1 ;;
    --yes|-y) ASK=0 ;;
  esac
done
[ -r /dev/tty ] || ASK=0

ask() {  # ask "Question" default -> prints the answer
  if [ "$ASK" -eq 1 ]; then
    printf '%s [%s]: ' "$1" "$2" > /dev/tty
    read -r ans < /dev/tty || ans=""
    echo "${ans:-$2}"
  else
    echo "$2"
  fi
}

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo:  sudo sh linux/install.sh"
  exit 1
fi

SRC_DIR=$(cd "$(dirname "$0")/.." && pwd)
if [ ! -f "$SRC_DIR/server.py" ]; then
  echo "Can't find server.py. Run this from inside the unzipped menu-board folder."
  exit 1
fi

# The person who ran sudo owns the app and runs the screen.
RUN_USER=${SUDO_USER:-}
if [ -z "$RUN_USER" ] || [ "$RUN_USER" = "root" ]; then
  RUN_USER=menuboard
  id "$RUN_USER" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$RUN_USER"
fi
RUN_HOME=$(getent passwd "$RUN_USER" | cut -d: -f6)
echo "==> Installing for user: $RUN_USER"

# Time zone matters for the midnight reset and the screen schedule.
CUR_TZ=$(timedatectl show -p Timezone --value 2>/dev/null || echo "")
case "$CUR_TZ" in ""|UTC|Etc/UTC|Etc/Universal) DEF_TZ=America/Los_Angeles ;; *) DEF_TZ=$CUR_TZ ;; esac
TZ_NEW=$(ask "Time zone" "$DEF_TZ")
if [ "$TZ_NEW" != "$CUR_TZ" ]; then
  if timedatectl set-timezone "$TZ_NEW" 2>/dev/null; then echo "    Time zone set to $TZ_NEW"
  else echo "    Couldn't set time zone $TZ_NEW (keeping ${CUR_TZ:-the current one})"; fi
fi
timedatectl set-ntp true 2>/dev/null || true

# A friendly network name: phones that support it can open http://<name>.local:8080/control
HOST_NEW=$(ask "Network name for this board" "menuboard")
HOST_NEW=$(echo "$HOST_NEW" | tr -cd 'a-zA-Z0-9-' | cut -c1-30)
if [ -n "$HOST_NEW" ] && [ "$HOST_NEW" != "$(hostname)" ]; then
  hostnamectl set-hostname "$HOST_NEW" 2>/dev/null || true
  if grep -q "^127.0.1.1" /etc/hosts; then
    sed -i "s/^127\.0\.1\.1.*/127.0.1.1\t$HOST_NEW/" /etc/hosts
  else
    printf '127.0.1.1\t%s\n' "$HOST_NEW" >> /etc/hosts
  fi
fi

echo "==> Installing packages (this can take a few minutes on a small board)"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q python3 sudo avahi-daemon unattended-upgrades >/dev/null || apt-get install -y python3 sudo
BROWSER=""
if [ "$SERVER_ONLY" -eq 0 ]; then
  apt-get install -y -q cage >/dev/null
  CAGE=$(command -v cage || echo /usr/bin/cage)
  if apt-get install -y -q chromium >/dev/null 2>&1; then
    BROWSER=$(command -v chromium)
  elif apt-get install -y -q chromium-browser >/dev/null 2>&1; then
    BROWSER=$(command -v chromium-browser)
  fi
  if [ -z "$BROWSER" ]; then
    echo "Couldn't install Chromium. Install it by hand (apt install chromium) and run this again."
    exit 1
  fi
  # Groups needed to use the screen, keyboard and GPU without a desktop.
  for g in video render input tty; do
    getent group "$g" >/dev/null && usermod -aG "$g" "$RUN_USER"
  done
fi

echo "==> Copying the app to $APP_DIR"
mkdir -p "$APP_DIR"
for f in server.py qr.py wait_for_server.py seed.json README.md CHANGELOG.md start-linux.sh VERSION; do
  cp "$SRC_DIR/$f" "$APP_DIR/"
done
rm -rf "$APP_DIR/public" && cp -r "$SRC_DIR/public" "$APP_DIR/public"
mkdir -p "$APP_DIR/data"
chown -R "$RUN_USER": "$APP_DIR"
chmod +x "$APP_DIR/start-linux.sh"

echo "==> Setting up Wi-Fi setup support"
install -o root -g root -m 0755 "$SRC_DIR/linux/netctl.py" /usr/local/sbin/menu-board-netctl
echo "$RUN_USER ALL=(root) NOPASSWD: /usr/local/sbin/menu-board-netctl" > /etc/sudoers.d/menu-board
chmod 0440 /etc/sudoers.d/menu-board
if command -v visudo >/dev/null && ! visudo -cf /etc/sudoers.d/menu-board >/dev/null; then
  rm -f /etc/sudoers.d/menu-board
  echo "    Couldn't add the Wi-Fi permission; Wi-Fi setup from the phone is off."
fi
if command -v nmcli >/dev/null && systemctl is-active --quiet NetworkManager; then
  NM_OK=1
else
  NM_OK=0
  echo "    Note: NetworkManager isn't running, so the TV can't walk you through Wi-Fi setup."
  echo "    The menu still works. To turn it on (with a cable or keyboard attached):"
  echo "      sudo apt install network-manager && sudo reboot"
fi

echo "==> Turning on automatic security updates and small logs"
printf 'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n' > /etc/apt/apt.conf.d/20auto-upgrades
mkdir -p /etc/systemd/journald.conf.d
printf '[Journal]\nSystemMaxUse=50M\n' > /etc/systemd/journald.conf.d/menu-board.conf

echo "==> Setting up the menu server to start at boot"
cat > /etc/systemd/system/menu-board.service <<EOF
[Unit]
Description=Menu board server
After=network-online.target
Wants=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$APP_DIR
Environment=PYTHONUNBUFFERED=1
ExecStart=/usr/bin/python3 $APP_DIR/server.py --no-qr
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

if [ "$SERVER_ONLY" -eq 0 ]; then
  echo "==> Setting up the TV screen to start at boot"
  cat > /etc/systemd/system/menu-board-screen.service <<EOF
[Unit]
Description=Menu board TV screen (full-screen browser)
After=systemd-user-sessions.service menu-board.service
Wants=menu-board.service
Conflicts=getty@tty1.service

[Service]
User=$RUN_USER
PAMName=login
TTYPath=/dev/tty1
StandardInput=tty
StandardOutput=journal
UtmpIdentifier=tty1
UtmpMode=user
Environment=XDG_SESSION_TYPE=wayland
ExecStartPre=/usr/bin/python3 $APP_DIR/wait_for_server.py
ExecStart=$CAGE -d -s -- $BROWSER --kiosk --ozone-platform=wayland --noerrdialogs --disable-infobars --no-first-run --disable-session-crashed-bubble --disable-features=TranslateUI --password-store=basic --check-for-update-interval=31536000 --user-data-dir=$RUN_HOME/.menu-board-browser http://localhost:$PORT/tv
Restart=always
RestartSec=5

[Install]
WantedBy=graphical.target
EOF
  # Remember how the board started before, so uninstall.sh can put it back.
  if [ ! -f "$APP_DIR/.before-install" ]; then
    DM=""
    systemctl is-enabled display-manager.service >/dev/null 2>&1 && \
      DM=$(basename "$(readlink -f /etc/systemd/system/display-manager.service)" .service)
    printf 'TARGET=%s\nDM=%s\n' "$(systemctl get-default)" "$DM" > "$APP_DIR/.before-install"
  fi
  . "$APP_DIR/.before-install"
  if [ -n "$DM" ]; then
    echo "==> Turning off the desktop login ($DM) so the menu can use the screen"
    systemctl disable "$DM" >/dev/null 2>&1 || true
  fi
  systemctl disable getty@tty1.service >/dev/null 2>&1 || true
  systemctl set-default graphical.target >/dev/null
  systemctl enable menu-board-screen.service >/dev/null
fi

systemctl daemon-reload
systemctl enable menu-board.service >/dev/null
systemctl restart menu-board.service

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo ""
echo "All set."
echo "  Version:         $(cat "$APP_DIR/VERSION" 2>/dev/null)"
echo "  Phone controls:  http://${IP:-<this board>}:$PORT/control"
echo "             or:  http://$(hostname).local:$PORT/control  (on most iPhones and newer Androids)"
if [ "$SERVER_ONLY" -eq 0 ]; then
  echo "  Reboot now (sudo reboot). The menu opens full-screen on the TV."
  if [ "$NM_OK" -eq 1 ]; then
    echo "  If the board isn't on Wi-Fi yet, the TV walks you through connecting it with a phone."
  fi
  echo "  Once it's online, the TV shows a QR code for 90 seconds. Scan it to open the controls."
fi
echo ""
echo "  PIN:                         2468 to start. Change it on the phone (Settings > Security)"
echo "  Reset a forgotten PIN:       sudo -u $RUN_USER python3 $APP_DIR/server.py --set-pin 1234"
echo "  User guide:                  http://${IP:-<this board>}:$PORT/guide"
echo "  Server log:                  journalctl -u menu-board -f"
echo "  Update the app later:        run this installer again from a newer menu-board folder"
echo "  Get the desktop/login back:  sudo sh $SRC_DIR/linux/uninstall.sh"
