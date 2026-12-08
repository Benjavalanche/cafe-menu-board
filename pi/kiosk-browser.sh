#!/bin/sh
# Shows the TV menu full-screen.
#   Kiosk mode: started by the desktop at login (~/.config/autostart/menu-board-kiosk.desktop),
#               and reopens the menu 30 seconds after the browser closes or crashes.
#   --once:     manual mode (menu-kiosk start). Opens it once; Alt+F4 closes it for good.
APP_DIR=/opt/menu-board
ONCE=""
[ "$1" = "--once" ] && ONCE=1
AUTOSTART="$HOME/.config/autostart/menu-board-kiosk.desktop"
PROFILE="$HOME/.menu-board-browser"
BROWSER=$(command -v chromium-browser || command -v chromium)
PORT=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("port") or 8080)' \
  "$APP_DIR/data/config.json" 2>/dev/null || echo 8080)

# Keep the screen on and hide the mouse pointer (X11 desktops; harmless elsewhere).
if [ -n "$DISPLAY" ] && command -v xset >/dev/null; then
  xset s off 2>/dev/null; xset s noblank 2>/dev/null; xset -dpms 2>/dev/null
fi
if command -v unclutter >/dev/null; then
  unclutter -idle 1 -root >/dev/null 2>&1 &
fi

python3 "$APP_DIR/wait_for_server.py"

while [ -n "$ONCE" ] || [ -f "$AUTOSTART" ]; do
  # After a power cut, don't show Chromium's "restore pages?" bubble.
  if [ -f "$PROFILE/Default/Preferences" ]; then
    sed -i 's/"exited_cleanly":false/"exited_cleanly":true/; s/"exit_type":"[^"]*"/"exit_type":"Normal"/' \
      "$PROFILE/Default/Preferences" 2>/dev/null
  fi
  "$BROWSER" --kiosk --disable-gpu --noerrdialogs --disable-infobars --no-first-run \
    --disable-session-crashed-bubble --disable-features=TranslateUI --password-store=basic \
    --check-for-update-interval=31536000 --overscroll-history-navigation=0 \
    --renderer-process-limit=2 --user-data-dir="$PROFILE" \
    "http://localhost:$PORT/tv" >/dev/null 2>&1
  [ -n "$ONCE" ] && break
  # Closed (Alt+F4) or crashed: wait 30 seconds, then show the menu again unless the kiosk was turned off.
  sleep 30
done
