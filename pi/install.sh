#!/bin/sh
# Install the Sunday Crumb menu board on a Raspberry Pi that has other jobs too
# (Pi-hole and so on). It only copies the app and adds the on/off commands:
# nothing starts at boot, and the network, the Pi's name and the desktop are left alone.
#
#   Run from inside the unzipped menu-board folder:   sudo sh pi/install.sh
#   Then:   menu-kiosk start / stop   (run it now, just this time)
#           menu-kiosk on / off       (kiosk mode: full screen at every boot)
#           menu-kiosk status    (addresses and a QR code for the phone)
#           menu-kiosk uninstall
set -e
APP_DIR=/opt/menu-board

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run with sudo:  sudo sh pi/install.sh"
  exit 1
fi
SRC_DIR=$(cd "$(dirname "$0")/.." && pwd)
if [ ! -f "$SRC_DIR/server.py" ]; then
  echo "Can't find server.py. Run this from inside the unzipped menu-board folder."
  exit 1
fi

# The desktop user (usually "pi") runs the menu and the full-screen browser.
RUN_USER=${SUDO_USER:-}
if [ -z "$RUN_USER" ] || [ "$RUN_USER" = "root" ]; then
  RUN_USER=$(getent passwd 1000 | cut -d: -f1)
fi
if [ -z "$RUN_USER" ]; then
  echo "Couldn't tell which user logs in to the desktop. Run this with sudo from that user's account."
  exit 1
fi
RUN_GROUP=$(id -gn "$RUN_USER")
OS=$( (. /etc/os-release && echo "$PRETTY_NAME") 2>/dev/null || echo "unknown Linux")
echo "==> System: $OS"
echo "==> Desktop user: $RUN_USER"

# Install only what's missing (a Raspbian desktop usually has all of it already).
find_browser() { command -v chromium-browser || command -v chromium || true; }
NEED=""
command -v python3 >/dev/null || NEED="$NEED python3"
[ -n "$(find_browser)" ] || NEED="$NEED chromium"
command -v unclutter >/dev/null || NEED="$NEED unclutter"   # hides the mouse pointer on the TV
if [ -n "$NEED" ]; then
  echo "==> Installing:$NEED (can take a few minutes on a Pi 3)"
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -q || echo "    (Couldn't refresh the package list. Trying anyway.)"
  for p in $NEED; do
    if [ "$p" = chromium ]; then
      apt-get install -y -q chromium-browser || apt-get install -y -q chromium || true
    else
      apt-get install -y -q "$p" || true
    fi
  done
fi

PY=$(command -v python3 || true)
if [ -z "$PY" ] || ! "$PY" -c 'import sys; sys.exit(sys.version_info < (3, 7))'; then
  echo ""
  echo "This Pi's Python is too old for the menu (it needs 3.7 or newer; Raspbian Buster or later)."
  echo "Python found: $($PY --version 2>&1 || echo none)"
  exit 1
fi
BROWSER=$(find_browser)
if [ -z "$BROWSER" ]; then
  echo "Couldn't install Chromium. Try: sudo apt install chromium-browser  (then run this again)"
  exit 1
fi
echo "==> Python: $($PY --version 2>&1)   Browser: $BROWSER"

# Stop a running copy before replacing its files.
systemctl stop menu-board.service 2>/dev/null || true

echo "==> Copying the app to $APP_DIR (a saved menu is kept)"
mkdir -p "$APP_DIR/data"
for f in server.py qr.py wait_for_server.py seed.json README.md CHANGELOG.md VERSION USER-GUIDE.html; do
  [ -f "$SRC_DIR/$f" ] && cp "$SRC_DIR/$f" "$APP_DIR/"
done
rm -rf "$APP_DIR/public" "$APP_DIR/pi"
cp -r "$SRC_DIR/public" "$APP_DIR/public"
cp -r "$SRC_DIR/pi" "$APP_DIR/pi"
printf 'RUN_USER=%s\n' "$RUN_USER" > "$APP_DIR/pi/kiosk.conf"

# Pick a port nothing else uses (Pi-hole's web page is sometimes moved to 8080). Kept once chosen.
PORT=$("$PY" - "$APP_DIR/data/config.json" <<'PYEOF'
import json, socket, sys
path = sys.argv[1]
try:
    with open(path, encoding="utf-8") as f:
        cfg = json.load(f)
except (OSError, ValueError):
    cfg = {}
def free(p):
    s = socket.socket()
    try:
        s.bind(("0.0.0.0", p))
        return True
    except OSError:
        return False
    finally:
        s.close()
port = cfg.get("port")
if not port:
    port = next((p for p in range(8080, 8100) if free(p)), 8080)
    cfg["port"] = port
    with open(path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)
print(port)
PYEOF
)
chown -R "$RUN_USER:$RUN_GROUP" "$APP_DIR"
echo "==> Menu port: $PORT"

# The server service is installed but NOT turned on. "menu-kiosk on" turns it on.
cat > /etc/systemd/system/menu-board.service <<UNIT
[Unit]
Description=Sunday Crumb menu board server
After=network-online.target
Wants=network-online.target

[Service]
User=$RUN_USER
WorkingDirectory=$APP_DIR
Environment=PYTHONUNBUFFERED=1
ExecStart=$PY $APP_DIR/server.py --no-qr
Restart=always
RestartSec=3
Nice=5

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload

install -m 0755 "$APP_DIR/pi/menu-kiosk" /usr/local/bin/menu-kiosk

# If the kiosk was already on, keep it running with the new files.
if systemctl is-enabled --quiet menu-board.service 2>/dev/null; then
  systemctl restart menu-board.service
fi

echo ""
echo "Installed. Nothing starts on its own yet."
echo "  Run it now, just this time:  menu-kiosk start   (menu-kiosk stop to stop)"
echo "  Kiosk mode, every boot:      menu-kiosk on      (menu-kiosk off to turn off)"
echo "  Status and QR code:          menu-kiosk status"
echo "  Remove it completely:        menu-kiosk uninstall"
"$PY" "$APP_DIR/pi/status.py"
